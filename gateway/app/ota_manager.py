"""本地固件库和一次性裸 TCP OTA 服务。

STM32 现有 Bootloader 接收的是原始 bin 字节流，因此这里不伪装成 HTTP OTA：
管理 API 负责校验和登记，服务线程只在一次升级任务期间发送已登记的 bin。
"""

import hashlib
import json
import os
import re
import socket
import threading
import time
import zlib
import struct


class OtaManager:
    def __init__(self, cfg):
        self.cfg = cfg
        self.root = os.path.abspath(cfg.CLOUD_FIRMWARE_DIR)
        os.makedirs(self.root, exist_ok=True)
        self.lock = threading.Lock()
        self.job = None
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
        if self.job and self.job["status"] in ("waiting_device", "sending"):
            raise ValueError("已有 OTA 任务正在执行")
        data = open(path, "rb").read()
        crc = zlib.crc32(data) & 0xffffffff
        job = {"version": version, "cmd_id": cmd_id, "status": "waiting_device",
               "size": len(data), "sent": 0, "crc32": f"0x{crc:08X}",
               "started_ts": time.time(), "error": "", "protocol": "chunk1"}
        with self.lock:
            self.job = job
        body = {"cmd_id": cmd_id, "cmd": "ota", "proto": "chunk1",
                "host": self.cfg.CLOUD_OTA_HOST, "port": self.cfg.CLOUD_OTA_PORT,
                "size": len(data), "crc": f"0x{crc:08X}"}
        if not publish(body):
            job["status"] = "publish_failed"
            job["error"] = "edge/cmd publish failed"
            return job
        ready = threading.Event()
        threading.Thread(target=self._serve, args=(data, job, ready), daemon=True, name="ota-serve").start()
        if not ready.wait(2.0):
            job["status"] = "failed"
            job["error"] = "OTA TCP 服务启动失败"
            return job
        return job

    def _serve(self, data, job, ready):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            server.bind(("0.0.0.0", self.cfg.CLOUD_OTA_PORT))
            server.listen(1)
            ready.set()
            server.settimeout(180)
            conn, _ = server.accept()
            with conn:
                job["status"] = "sending"
                conn.settimeout(30)
                for seq, pos in enumerate(range(0, len(data), 4096)):
                    block = data[pos:pos + 4096]
                    header = struct.pack("<IIIHH", 0x4F544133, seq, pos, len(block), 0)
                    frame_crc = zlib.crc32(header)
                    frame_crc = zlib.crc32(block, frame_crc) & 0xffffffff
                    frame = header + block + struct.pack("<I", frame_crc)
                    acknowledged = False
                    for attempt in range(3):
                        conn.sendall(frame)
                        ack = self._recv_exact(conn, 16)
                        if len(ack) != 16:
                            continue
                        magic, ack_seq, next_pos, status = struct.unpack("<IIII", ack)
                        if magic == 0x4F544134 and ack_seq == seq and status == 0 and next_pos == pos + len(block):
                            acknowledged = True
                            break
                    if not acknowledged:
                        raise RuntimeError(f"device chunk ACK failed seq={seq} offset={pos}")
                    job["sent"] = pos + len(block)
                    job["last_ack"] = seq
                job["status"] = "sent"
            job["finished_ts"] = time.time()
            job["result"] = "all chunks acknowledged; device will reboot and Bootloader will apply"
        except Exception as exc:
            ready.set()
            job["status"] = "failed"
            job["error"] = str(exc)
        finally:
            server.close()
            with self.lock:
                self.history.append(dict(job, action="ota"))
                self._save_history()

    @staticmethod
    def _recv_exact(conn, size):
        data = bytearray()
        while len(data) < size:
            block = conn.recv(size - len(data))
            if not block:
                break
            data.extend(block)
        return bytes(data)

    def snapshot(self):
        with self.lock:
            return dict(self.job) if self.job else None

