"""Quick environment check: python check_setup.py"""

import sys

from core.util import setup_runtime

setup_runtime()

print(f"Python {sys.version.split()[0]}")
for mod in ("cv2", "numpy", "ultralytics", "sounddevice", "plyer", "PySide6"):
    try:
        m = __import__(mod)
        print(f"  OK   {mod} {getattr(m, '__version__', '')}")
    except Exception as e:
        print(f"  FAIL {mod}: {e}")

try:
    import cv2
    for i in range(3):
        backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
        cap = cv2.VideoCapture(i, backend)
        ok = cap.isOpened() and cap.read()[0]
        print(f"  camera index {i}: {'FOUND' if ok else 'not available'}")
        cap.release()
except Exception as e:
    print(f"  camera check failed: {e}")

try:
    import sounddevice as sd
    inputs = [d["name"] for d in sd.query_devices() if d["max_input_channels"] > 0]
    print(f"  microphones: {inputs if inputs else 'none found'}")
except Exception as e:
    print(f"  microphone check failed: {e}")
