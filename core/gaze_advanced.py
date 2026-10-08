"""Sustained-watching detector: someone facing the camera for N seconds."""

import time


class WatchingDetector:
    def __init__(self, config, grace_seconds=1.0):
        self.threshold = config.get("watching_seconds", 4)
        self.grace = grace_seconds        # tolerate brief face-detection flicker
        self.watch_start = None
        self.last_facing = 0.0

    def update(self, someone_facing):
        """Call once per frame. Returns (watching: bool, seconds: float)."""
        now = time.time()
        if someone_facing:
            self.last_facing = now
            if self.watch_start is None:
                self.watch_start = now
        elif self.watch_start is not None and now - self.last_facing > self.grace:
            self.watch_start = None

        if self.watch_start is None:
            return False, 0.0
        secs = now - self.watch_start
        return secs >= self.threshold, secs
