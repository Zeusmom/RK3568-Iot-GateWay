"""SQLite 落库 + 补传队列来源。

每条样本带 fwd 标记：
    fwd=0  还没成功上云（断网期间会一直堆着）
    fwd=1  云端已确认收到（QoS1 已发布）
历史库自动迁移，老数据一律视为已上传，避免升级后一次性刷屏。
"""

import os
import sqlite3
import threading
import time


class Store:
    def __init__(self, path: str, keep_days: int = 7):
        self.path = path
        self.keep_days = keep_days
        self.conn = None
        self.lock = threading.Lock()

    def open(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        # 采集数据允许"掉电丢最后几行"，用 NORMAL 换吞吐：每行一次 fsync 在 eMMC 上
        # 只能跑到 ~250 行/秒（压测实测），改后 500 行/秒仍可全量入库
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS samples (
                   ts       REAL    NOT NULL,
                   seq      INTEGER NOT NULL,
                   temp     REAL, humi REAL, lux REAL, press REAL, uv REAL,
                   temp_ext REAL, humi_ext REAL,
                   source   TEXT,
                   fwd      INTEGER NOT NULL DEFAULT 0
               )"""
        )
        # 老库迁移：补 fwd 列；已有历史数据标记为已上传
        cols = {row[1] for row in self.conn.execute("PRAGMA table_info(samples)")}
        if "fwd" not in cols:
            self.conn.execute("ALTER TABLE samples ADD COLUMN fwd INTEGER NOT NULL DEFAULT 0")
            self.conn.execute("UPDATE samples SET fwd=1")
            print("[DB] migrated: added column fwd, 历史数据标记为已上传")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_samples_ts ON samples(ts)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_samples_fwd ON samples(fwd)")
        # 同一帧可能被 broker 重投多次（断线重连 / QoS 重发），用 (ts, seq) 兜底去重：
        # ts 是设备整秒时间戳、seq 是帧序号，一帧唯一的组合；重复帧直接丢弃。
        try:
            self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_samples_ts_seq ON samples(ts, seq)")
        except sqlite3.IntegrityError:
            self.conn.execute(
                "DELETE FROM samples WHERE rowid NOT IN"
                " (SELECT MIN(rowid) FROM samples GROUP BY ts, seq)")
            self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_samples_ts_seq ON samples(ts, seq)")
            print("[DB] 检测到重复帧，已按 (ts,seq) 去重并建立唯一索引")
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS events (
                   ts      REAL NOT NULL,
                   type    TEXT,
                   level   TEXT,
                   key     TEXT,
                   rule    TEXT,
                   value   REAL,
                   state   TEXT,
                   msg     TEXT,
                   ack_ts  REAL,
                   ack_by  TEXT
               )"""
        )
        # 老库迁移：补 type/level/ack 列，并按 key/state 回填历史事件
        ev_cols = {row[1] for row in self.conn.execute("PRAGMA table_info(events)")}
        if "type" not in ev_cols:
            self.conn.execute("ALTER TABLE events ADD COLUMN type TEXT")
            self.conn.execute(
                "UPDATE events SET type = CASE WHEN key='link' THEN 'link' ELSE 'alarm' END")
            print("[DB] migrated: events 增加 type 列（历史事件按 key 回填）")
        if "level" not in ev_cols:
            self.conn.execute("ALTER TABLE events ADD COLUMN level TEXT")
            self.conn.execute(
                "UPDATE events SET level = CASE WHEN state='recover' THEN 'info' ELSE 'warn' END")
            print("[DB] migrated: events 增加 level 列（历史事件按 state 回填）")
        if "ack_ts" not in ev_cols:
            self.conn.execute("ALTER TABLE events ADD COLUMN ack_ts REAL")
        if "ack_by" not in ev_cols:
            self.conn.execute("ALTER TABLE events ADD COLUMN ack_by TEXT")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts)")
        self.conn.commit()
        cutoff = time.time() - self.keep_days * 86400
        self.conn.execute("DELETE FROM samples WHERE ts < ?", (cutoff,))
        self.conn.commit()
        print(f"[DB] {os.path.abspath(self.path)} (keep {self.keep_days}d, pending {self.pending_count()})")

    def insert(self, sample: dict):
        if self.conn is None:
            return
        with self.lock:
            self.conn.execute(
                "INSERT OR IGNORE INTO samples (ts, seq, temp, humi, lux, press, uv,"
                " temp_ext, humi_ext, source, fwd) VALUES (?,?,?,?,?,?,?,?,?,?,0)",
                (
                    sample.get("ts"), sample.get("seq", 0),
                    sample.get("temp"), sample.get("humi"), sample.get("lux"),
                    sample.get("press"), sample.get("uv"),
                    sample.get("temp_ext"), sample.get("humi_ext"),
                    sample.get("source", ""),
                ),
            )
            self.conn.commit()

    def count(self) -> int:
        if self.conn is None:
            return 0
        with self.lock:
            row = self.conn.execute("SELECT COUNT(*) FROM samples").fetchone()
        return int(row[0]) if row else 0

    # ---------------------------- 补传 ----------------------------
    def pending_count(self) -> int:
        if self.conn is None:
            return 0
        with self.lock:
            row = self.conn.execute("SELECT COUNT(*) FROM samples WHERE fwd=0").fetchone()
        return int(row[0]) if row else 0

    def fetch_pending(self, limit: int = 50) -> list:
        """按入库顺序取待补传样本（rowid 递增 = 时间顺序）。"""
        if self.conn is None:
            return []
        with self.lock:
            rows = self.conn.execute(
                "SELECT rowid, ts, seq, temp, humi, lux, press, uv, temp_ext, humi_ext, source"
                " FROM samples WHERE fwd=0 ORDER BY rowid LIMIT ?", (limit,)
            ).fetchall()
        keys = ("rowid", "ts", "seq", "temp", "humi", "lux",
                "press", "uv", "temp_ext", "humi_ext", "source")
        return [dict(zip(keys, r)) for r in rows]

    def mark_forwarded(self, rowids):
        if self.conn is None or not rowids:
            return
        with self.lock:
            self.conn.executemany(
                "UPDATE samples SET fwd=1 WHERE rowid=?", [(i,) for i in rowids]
            )
            self.conn.commit()

    def history(self, seconds: float, limit: int = 20000) -> list:
        """按时间范围取历史（用于长时间窗曲线，内存里只留最近 N 点）。"""
        if self.conn is None or seconds <= 0:
            return []
        since = time.time() - seconds
        with self.lock:
            rows = self.conn.execute(
                "SELECT ts, seq, temp, humi, lux, press, uv, temp_ext, humi_ext, source"
                " FROM samples WHERE ts >= ? ORDER BY ts LIMIT ?", (since, limit)
            ).fetchall()
        keys = ("ts", "seq", "temp", "humi", "lux", "press",
                "uv", "temp_ext", "humi_ext", "source")
        return [dict(zip(keys, r)) for r in rows]

    # ---------------------------- 告警事件 ----------------------------
    def insert_event(self, ev: dict):
        if self.conn is None:
            return
        with self.lock:
            self.conn.execute(
                "INSERT INTO events (ts, type, level, key, rule, value, state, msg)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (ev.get("ts"), ev.get("type"), ev.get("level"), ev.get("key"),
                 ev.get("rule"), ev.get("value"), ev.get("state"), ev.get("msg")),
            )
            self.conn.commit()

    def list_events(self, limit: int = 100) -> list:
        if self.conn is None:
            return []
        with self.lock:
            rows = self.conn.execute(
                "SELECT rowid, ts, type, level, key, rule, value, state, msg, ack_ts, ack_by"
                " FROM events ORDER BY ts DESC LIMIT ?", (max(1, min(1000, limit)),)
            ).fetchall()
        keys = ("id", "ts", "type", "level", "key", "rule", "value", "state",
                "msg", "ack_ts", "ack_by")
        return [dict(zip(keys, r)) for r in rows]

    def ack_event(self, event_id: int, by: str = "web"):
        """把一条事件标记为已确认；已确认过或不存在返回 None。"""
        if self.conn is None:
            return None
        with self.lock:
            cur = self.conn.execute(
                "UPDATE events SET ack_ts=?, ack_by=? WHERE rowid=? AND ack_ts IS NULL",
                (time.time(), by, event_id))
            self.conn.commit()
            if cur.rowcount == 0:
                return None
            row = self.conn.execute(
                "SELECT rowid, ts, type, level, key, rule, value, state, msg, ack_ts, ack_by"
                " FROM events WHERE rowid=?", (event_id,)).fetchone()
        keys = ("id", "ts", "type", "level", "key", "rule", "value", "state",
                "msg", "ack_ts", "ack_by")
        return dict(zip(keys, row)) if row else None

    def count_events(self) -> int:
        if self.conn is None:
            return 0
        with self.lock:
            row = self.conn.execute("SELECT COUNT(*) FROM events").fetchone()
        return int(row[0]) if row else 0

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None
