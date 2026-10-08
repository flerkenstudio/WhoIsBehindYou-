import os
import time

import numpy as np

from capture.recorder import Recorder
from core.config import DEFAULTS
from storage.logger import Logger


def cfg(tmp_path):
    c = dict(DEFAULTS)
    c.update(evidence_dir=str(tmp_path), pre_roll_seconds=1, clip_seconds=2)
    return c


def test_snapshot_and_clip(tmp_path):
    rec = Recorder(cfg(tmp_path))
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    snap = rec.snapshot(frame, [(10, 10, 50, 50)])
    assert os.path.exists(snap)

    for _ in range(5):
        rec.feed(frame)
        time.sleep(0.05)
    path = rec.start_clip()
    end = time.time() + 1.3
    while time.time() < end:
        rec.feed(frame)
        time.sleep(0.05)
    rec.close()
    assert os.path.exists(path) and os.path.getsize(path) > 0


def test_cleanup_removes_only_old_media(tmp_path):
    rec = Recorder(cfg(tmp_path))
    old = tmp_path / "alert_old.jpg"
    keep = tmp_path / ".gitkeep"
    old.write_bytes(b"x")
    keep.write_bytes(b"")
    t = time.time() - 30 * 86400
    os.utime(old, (t, t))
    os.utime(keep, (t, t))
    rec.cleanup(retention_days=7)
    assert not old.exists() and keep.exists()


def test_logger_roundtrip(tmp_path):
    lg = Logger(tmp_path / "e.db")
    lg.log(2, "hello", "a.jpg", "a.mp4")
    rows = lg.recent()
    assert rows[0][1] == 2 and rows[0][2] == "hello"
    lg.close()
