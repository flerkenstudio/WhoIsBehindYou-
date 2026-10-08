"""Config loading/saving. All paths are resolved relative to the project root."""

import json
import sys
from pathlib import Path

if getattr(sys, "frozen", False):          # PyInstaller exe
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_PATH = BASE_DIR / "config.json"
ZONE_PATH = BASE_DIR / "zone.json"
DB_PATH = BASE_DIR / "events.db"

DEFAULTS = {
    "camera_index": 0,
    "idle_fps": 5,
    "active_fps": 15,
    "motion_sensitivity": 800,
    "person_confidence": 0.5,
    "zone": None,
    "cooldown_seconds": 60,
    "persistence_frames": 5,
    "clip_seconds": 8,
    "pre_roll_seconds": 5,
    "mic_threshold_db": -40,
    "retention_days": 7,
    "evidence_dir": "evidence",
    "watching_seconds": 4,
    "recheck_seconds": 1.0,
    "exclude_owner": True,
    "audio_enabled": True,
    "yolo_model": "yolov8n.pt",
}


def load_config():
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    if ZONE_PATH.exists():
        try:
            with open(ZONE_PATH, "r", encoding="utf-8") as f:
                cfg["zone"] = json.load(f)
        except Exception:
            pass
    return cfg


def save_config(cfg):
    data = dict(cfg)
    data["zone"] = None          # zone lives in zone.json
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def save_zone(zone):
    """Persist zone [x1,y1,x2,y2]; pass None to clear."""
    if zone is None:
        if ZONE_PATH.exists():
            ZONE_PATH.unlink()
        return
    with open(ZONE_PATH, "w", encoding="utf-8") as f:
        json.dump(list(zone), f)


def resolve_evidence_dir(cfg):
    p = Path(cfg.get("evidence_dir", "evidence"))
    return p if p.is_absolute() else BASE_DIR / p
