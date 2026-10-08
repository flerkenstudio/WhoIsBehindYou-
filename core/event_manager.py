"""Fusion engine: camera + audio + gaze -> risk level + alerts."""

import time

from core.gaze import GazeDetector
from core.gaze_advanced import WatchingDetector
from core.tracker import Tracker

RISK_LEVELS = {0: "NORMAL", 1: "AWARENESS", 2: "WARNING", 3: "HIGH"}


class EventManager:
    def __init__(self, config, on_alert):
        self.cfg = config
        self.on_alert = on_alert          # callback(risk, message, frame, boxes)
        self.tracker = Tracker(persistence_frames=config["persistence_frames"])
        self.gaze = GazeDetector()
        self.watcher = WatchingDetector(config)
        self.owner_ids = set()
        self.audio_active = False
        self.last_alert_time = 0.0
        self.last_risk = 0

    def set_audio(self, active):
        self.audio_active = bool(active)

    def _in_zone(self, box):
        zone = self.cfg.get("zone")
        if not zone:
            return True
        x1, y1, x2, y2 = box
        zx1, zy1, zx2, zy2 = zone
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        return zx1 <= cx <= zx2 and zy1 <= cy <= zy2

    def _split_owner(self, confirmed, faces, frame_w):
        """Separate the owner (sits centered, face toward camera) from other people.
        Once a track is identified as the owner it stays the owner while it lives."""
        if not self.cfg.get("exclude_owner", True):
            return [], confirmed

        owner_face = GazeDetector.find_owner(faces, frame_w)
        if owner_face is not None:
            ox, oy, ow, oh = owner_face
            fx, fy = ox + ow / 2, oy + oh / 2
            for p in confirmed:
                x1, y1, x2, y2 = p.box
                centered = abs((x1 + x2) / 2 - frame_w / 2) < frame_w * 0.25
                if x1 <= fx <= x2 and y1 <= fy <= y2 and centered:
                    self.owner_ids.add(p.id)

        self.owner_ids &= {p.id for p in self.tracker.persons}
        owners = [p for p in confirmed if p.id in self.owner_ids]
        others = [p for p in confirmed if p.id not in self.owner_ids]
        return owners, others

    def process_frame(self, camera, detected=True):
        """camera needs .persons, .faces, .frame. `detected` = detection ran this frame.
        Returns (risk, other_persons, owners)."""
        frame = camera.frame
        if detected:
            confirmed = self.tracker.update(camera.persons)
        else:
            confirmed = self.tracker.confirmed_persons()
        confirmed = [p for p in confirmed if self._in_zone(p.box)]

        owners, others = self._split_owner(confirmed, camera.faces, frame.shape[1])

        if detected:
            for p in others:
                p.facing, _ = self.gaze.facing_camera(frame, p.box)

        persons_present = len(others) > 0
        someone_facing = any(p.facing for p in others)
        watching, watch_secs = self.watcher.update(someone_facing)

        if persons_present and someone_facing and self.audio_active:
            risk = 3
        elif persons_present:
            risk = 2
        elif self.audio_active:
            risk = 1
        else:
            risk = 0
        if watching and persons_present:
            risk = 3

        if risk >= 2:
            now = time.time()
            if now - self.last_alert_time > self.cfg["cooldown_seconds"]:
                self.last_alert_time = now
                if watching:
                    msg = f"Someone has been watching your screen for {watch_secs:.0f}s"
                elif risk == 3:
                    msg = "Person facing your screen and sound detected"
                else:
                    msg = "A person appears to be behind you"
                self.on_alert(risk, msg, frame, [p.box for p in others])

        self.last_risk = risk
        return risk, others, owners
