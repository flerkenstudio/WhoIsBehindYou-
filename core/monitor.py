"""Monitor: ties camera + audio + fusion + evidence together.
Used by both the CLI (main.py) and the GUI (gui/dashboard.py)."""

import time

from alert.notifier import beep, notify
from capture.recorder import Recorder
from core.audio_detector import AudioDetector
from core.camera_detector import CameraDetector
from core.config import DB_PATH
from core.event_manager import EventManager
from storage.logger import Logger


class Monitor:
    def __init__(self, cfg, notify_desktop=True, on_event=None):
        self.cfg = cfg
        self.notify_desktop = notify_desktop
        self.on_event = on_event            # callback(risk, message, snapshot_path)

        self.camera = CameraDetector(cfg)
        self.recorder = Recorder(cfg)
        self.logger = Logger(DB_PATH)
        self.audio = AudioDetector(cfg, on_sound=lambda db: print(f"[audio] sound {db:.0f} dBFS")) \
            if cfg.get("audio_enabled", True) else None
        self.manager = EventManager(cfg, self._handle_alert)

        self.frame = None
        self.risk = 0
        self.persons = []
        self.owners = []
        self.delay = 1.0 / cfg["idle_fps"]
        self._last_detect = 0.0
        self._last_cleanup = time.time()

    def start(self):
        self.camera.load_model()            # download/load YOLO up front
        if self.audio:
            self.audio.start()

    def _handle_alert(self, risk, message, frame, boxes):
        snap = self.recorder.snapshot(frame, boxes)
        clip = self.recorder.start_clip()
        self.logger.log(risk, message, snap, clip)
        if self.notify_desktop:
            notify("WhoIsBehindYou?", message)
        beep()
        if self.on_event:
            self.on_event(risk, message, snap)

    def step(self):
        """Process one frame. Returns the frame, or None if the camera dropped it."""
        frame = self.camera.read_frame()
        if frame is None:
            return None
        self.frame = frame
        self.recorder.feed(frame)

        now = time.time()
        motion = self.camera.detect_motion(frame)
        recheck_due = now - self._last_detect >= self.cfg["recheck_seconds"]
        detected = motion or self.manager.tracker.has_persons() or recheck_due

        if detected:
            self.camera.detect_persons(frame)
            self.camera.detect_faces(frame)
            self._last_detect = now
        else:
            self.camera.persons = []
            self.camera.faces = []

        self.delay = 1.0 / (self.cfg["active_fps"] if detected else self.cfg["idle_fps"])
        self.manager.set_audio(self.audio.is_active() if self.audio else False)
        self.risk, self.persons, self.owners = self.manager.process_frame(
            self.camera, detected=detected)

        if now - self._last_cleanup > 3600:
            self.recorder.cleanup()
            self._last_cleanup = now
        return frame

    def close(self):
        if self.audio:
            self.audio.stop()
        self.recorder.close()
        self.camera.release()
        self.logger.close()
