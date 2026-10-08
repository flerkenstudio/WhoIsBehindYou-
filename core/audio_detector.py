"""Microphone monitoring: loudness (dBFS) threshold detection."""

import threading
import time

import numpy as np


class AudioDetector:
    def __init__(self, config, on_sound=None):
        self.cfg = config
        self.on_sound = on_sound
        self.running = False
        self.last_loud = 0.0
        self._last_notified = 0.0
        self.available = False
        self.error = None
        self.thread = None

    def is_active(self, window=2.0):
        """True if a loud sound was heard within the last `window` seconds."""
        return self.last_loud > 0 and (time.time() - self.last_loud) < window

    def _loop(self):
        try:
            import sounddevice as sd

            def callback(indata, frames, time_info, status):
                if not self.running:
                    return
                rms = float(np.sqrt(np.mean(indata.astype(np.float32) ** 2)))
                db = 20 * np.log10(max(rms, 1e-6))      # dBFS, 0 = max, quiet room ~ -60
                if db > self.cfg["mic_threshold_db"]:
                    now = time.time()
                    self.last_loud = now
                    if self.on_sound and now - self._last_notified > 5:
                        self._last_notified = now
                        self.on_sound(db)

            with sd.InputStream(callback=callback, channels=1, samplerate=16000,
                                blocksize=1024, dtype="float32"):
                self.available = True
                while self.running:
                    time.sleep(0.1)
        except Exception as e:          # no mic / permission denied / PortAudio error
            self.error = str(e)
            self.available = False
            print(f"[audio] disabled: {e}")

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
