"""STM32 chunk1 分块服务。下载按设备 ACK 计数，启动结果来自 edge/diag。"""

import hashlib
import json
import os
import re
import socket
import struct
import threading
import time
import zlib

BLOCK = 4096
ACTIVE = ("waiting_device", "sending", "reconnecting", "applying", "testing")
BOOT_RESULT = {3: "rejected", 4: "testing", 5: "confirmed", 6: "rolled_back"}


class OtaManager:
    def __init__(self, cfg):
        self.cfg = cfg
        self.root = os.path.abspath(cfg.CLOUD_FIRMWARE_DIR)
        os.makedirs(self.root, exist_ok=True)
        self.lock = threading.Lock()
        self.job = None
        self.boot_seq = None
        self.done = threading.Event()
        self.history = []
        self._load_history()

    def _history_path(self):
        return os.path.join(self.root, "history.json")

    def _load_history(self):
        try:
            with open(self._history_path(), encoding="utf-8") as f:
                self.history = json.load(f)
        except (OSError, ValueError):
            self.history = []

    def _save_history(self):
        tmp = self._history_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.history[-100:], f, ensure_ascii=False, indent=2)
        os.replace(tmp, self._history_path())

    @staticmethod
    def _safe_version(version):
        if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,48}", version):
            raise ValueError("版本号只允许字母、数字、下划线、点和短横线")
        return version

    def upload(self, version, data):
        version = self._safe_version(version)
        if not data or len(data) > 960 * 1024:
            raise ValueError("固件大小必须在 1B~960KiB")
        if len(data) < 8:
            raise ValueError("固件过小")
        sp = int.from_bytes(data[0:4], "little")
        pc = int.from_bytes(data[4:8], "little")
        if not (0x20000000 <= sp <= 0x20020000 and pc & 1 and 0x08010000 <= (pc & ~1) < 0x08100000):
            raise ValueError("STM32 向量表无效")
        path = os.path.join(self.root, version + ".bin")
        sha = hashlib.sha256(data).hexdigest()
        crc = zlib.crc32(data) & 0xffffffff
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        item = {"version": version, "path": path, "size": len(data), "crc32": f"0x{crc:08X}",
                "sha256": sha, "uploaded_ts": time.time()}
        with self.lock:
            self.history.append(dict(item, action="upload", status="verified"))
            self._save_history()
        return item

    def catalog(self):
        result = []
        for name in os.listdir(self.root):
            if not name.endswith(".bin"):
                continue
            path = os.path.join(self.root, name)
            try:
                version = name[:-4]
                item = next((x for x in reversed(self.history)
                             if x.get("action") == "upload" and x.get("version") == version), {})
                result.append({"version": version, "size": os.path.getsize(path),
                               "path": path, "sha256": self._sha256_file(path),
                               "crc32": item.get("crc32"), "uploaded_ts": item.get("uploaded_ts")})
            except OSError:
                pass
        return sorted(result, key=lambda x: x["version"], reverse=True)

    @staticmethod
    def _sha256_file(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        return h.hexdigest()

    def start(self, version, cmd_id, publish):
        version = self._safe_version(version)
        path = os.path.join(self.root, version + ".bin")
        if not os.path.isfile(path):
            raise ValueError("固件版本不存在")
        with open(path, "rb") as f:
            data = f.read()
        if not 8 <= len(data) <= 960 * 1024:
            raise ValueError("固件大小无效")
        crc = zlib.crc32(data) & 0xffffffff
        job = {"version": version, "cmd_id": cmd_id, "status": "waiting_device",
               "size": len(data), "sent": 0, "crc32": f"0x{crc:08X}",
               "started_ts": time.time(), "error": "", "protocol": "chunk1",
               "reconnects": 0, "retries": 0}
        with self.lock:
            if self.job and self.job["status"] in ACTIVE:
                raise ValueError("已有 OTA 任务正在执行")
            self.job = job
            self.done.clear()
            job["previous_seq"] = self.boot_seq
        body = {"cmd_id": cmd_id, "cmd": "ota", "proto": "chunk1",
                "host": self.cfg.CLOUD_OTA_HOST, "port": self.cfg.CLOUD_OTA_PORT,
                "size": len(data), "crc": f"0x{crc:08X}"}
        server = None
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", self.cfg.CLOUD_OTA_PORT))
            server.listen(2)
            if not publish(body):
                raise RuntimeError("edge/cmd publish failed")
            threading.Thread(target=self._serve, args=(server, data, job),
                             daemon=True, name="ota-serve").start()
        except Exception as exc:
            if server:
                server.close()
            self._finish(job, "publish_failed", str(exc))
        return dict(job)

    def _finish(self, job, status, error=""):
        with self.lock:
            job.update(status=status, error=error, finished_ts=time.time())
            self.history.append(dict(job, action="ota"))
            self._save_history()

    def note_boot(self, data):
        seq = data.get("ota_seq")
        state = data.get("ota_state")
        if type(seq) is not int or type(state) is not int:
            return
        with self.lock:
            self.boot_seq = seq
            job = self.job
            if (not job or job["status"] not in ("applying", "testing")
                    or data.get("ota_crc") != job["crc32"] or state not in BOOT_RESULT):
                return
            previous = job["previous_seq"]
            if previous is not None and not 0 < (seq - previous) % 2**32 < 2**31:
                return
            job.update(boot_seq=seq, reported_fw=data["fw"])
            if state == 4:
                job["status"] = "testing"
            else:
                job["result"] = BOOT_RESULT[state]
                self.done.set()

    def _serve(self, server, data, job):
        try:
            with server:
                server.settimeout(45)
                while True:
                    conn, _ = server.accept()
                    try:
                        with conn:
                            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                            conn.settimeout(6)
                            job["status"] = "sending"
                            self._send_blocks(conn, data, job)
                        break
                    except OSError as exc:
                        # 丢弃不完整 ACK，重连后从首个未确认块重发。
                        if job["reconnects"] >= 2:
                            raise
                        job.update(status="reconnecting", last_disconnect=str(exc),
                                   reconnects=job["reconnects"] + 1)
                        server.settimeout(8)
            job.update(status="applying", transfer_finished_ts=time.time())
            self.done.wait(180)
            with self.lock:
                result = job.get("result", "unconfirmed")
            self._finish(job, result, "未收到启动确认" if result == "unconfirmed" else "")
        except Exception as exc:
            self._finish(job, "failed", f'{job["status"]} seq={job["sent"] // BLOCK} '
                         f'offset={job["sent"]}: {exc}')

    def _send_blocks(self, conn, data, job):
        for pos in range(job["sent"], len(data), BLOCK):
            seq, block = pos // BLOCK, data[pos:pos + BLOCK]
            packet = struct.pack("<IIIHH", 0x4F544133, seq, pos, len(block), 0) + block
            frame = packet + struct.pack("<I", zlib.crc32(packet))
            for attempt in range(3):
                start = time.monotonic()
                job.update(waiting_seq=seq, waiting_since=time.time())
                conn.sendall(frame)
                ack = self._recv_exact(conn, 16)
                magic, ack_seq, end, code = struct.unpack("<IIII", ack)
                if magic != 0x4F544134 or ack_seq != seq:
                    raise RuntimeError(f"invalid ACK seq={ack_seq}")
                if code == 3 and end == pos and attempt < 2:
                    job["retries"] += 1
                    continue
                if code or end != pos + len(block):
                    raise RuntimeError(f"device ACK code={code} next={end}")
                job.update(sent=end, last_ack=seq, last_ack_ts=time.time(), waiting_seq=None,
                           ack_ms=round((time.monotonic() - start) * 1000, 1))
                break

    @staticmethod
    def _recv_exact(conn, size):
        data = bytearray()
        deadline = time.monotonic() + 6
        while len(data) < size:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("ACK timeout")
            conn.settimeout(remaining)
            block = conn.recv(size - len(data))
            if not block:
                raise ConnectionError(f"EOF after {len(data)} ACK bytes")
            data.extend(block)
        conn.settimeout(6)
        return bytes(data)

    def snapshot(self):
        with self.lock:
            if not self.job:
                return None
            job = dict(self.job)
            if job["status"] == "sending" and job.get("waiting_seq") is not None:
                job["wait_s"] = round(max(0, time.time() - job["waiting_since"]), 1)
            return job

