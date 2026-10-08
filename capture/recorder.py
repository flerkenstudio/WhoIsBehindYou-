"""Evidence capture: snapshot + clip with pre-roll. Clip recording is non-blocking:
the main loop keeps calling feed(); frames are collected and written in a thread."""

import threading
import time
from collections import deque

import cv2

from core.config import resolve_evidence_dir

EXTS = (".jpg", ".mp4")


class Recorder:
    def __init__(self, config):
        self.cfg = config
        self.dir = resolve_evidence_dir(config)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.pre_roll = float(config.get("pre_roll_seconds", 5))
        self.clip_seconds = float(config.get("clip_seconds", 8))
        self.buffer = deque()          # (timestamp, frame)
        self._active = None            # dict(path, frames, end)
        self._writers = []

    @staticmethod
    def _stamp():
        return time.strftime("%Y%m%d_%H%M%S")

    # ---- rolling buffer + active clip ----
    def feed(self, frame):
        """Call once per loop iteration."""
        now = time.time()
        f = frame.copy()
        self.buffer.append((now, f))
        while self.buffer and now - self.buffer[0][0] > self.pre_roll:
            self.buffer.popleft()
        if self._active is not None:
            self._active["frames"].append((now, f))
            if now >= self._active["end"]:
                self._finish_clip()

    def snapshot(self, frame, boxes=None):
        img = frame.copy()
        for (x1, y1, x2, y2) in (boxes or []):
            cv2.rectangle(img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
        path = self.dir / f"alert_{self._stamp()}.jpg"
        cv2.imwrite(str(path), img)
        print(f"[evidence] snapshot saved: {path}")
        return str(path)

    def start_clip(self):
        """Begin a clip (pre-roll + post-roll). Returns the path it will be written to."""
        if self._active is not None:
            return self._active["path"]
        path = self.dir / f"clip_{self._stamp()}.mp4"
        post = max(1.0, self.clip_seconds - self.pre_roll)
        self._active = {
            "path": str(path),
            "frames": list(self.buffer),
            "end": time.time() + post,
        }
        return str(path)

    def _finish_clip(self):
        job, self._active = self._active, None
        t = threading.Thread(target=self._write_clip,
                             args=(job["path"], job["frames"]), daemon=True)
        t.start()
        self._writers.append(t)

    @staticmethod
    def _write_clip(path, frames):
        if len(frames) < 2:
            return
        duration = frames[-1][0] - frames[0][0]
        fps = (len(frames) - 1) / duration if duration > 0 else 10.0
        fps = max(1.0, min(30.0, fps))
        h, w = frames[0][1].shape[:2]
        writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        for _, f in frames:
            writer.write(f)
        writer.release()
        print(f"[evidence] clip saved: {path}")

    def close(self):
        """Flush an in-progress clip and wait for writers."""
        if self._active is not None:
            self._finish_clip()
        for t in self._writers:
            t.join(timeout=10)

    # ---- retention ----
    def cleanup(self, retention_days=None):
        days = retention_days or self.cfg.get("retention_days", 7)
        cutoff = time.time() - days * 86400
        for p in self.dir.iterdir():
            if p.suffix.lower() in EXTS and p.stat().st_mtime < cutoff:
                try:
                    p.unlink()
                    print(f"[evidence] deleted old file: {p.name}")
                except OSError:
                    pass
