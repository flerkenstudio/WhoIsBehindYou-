"""Camera pipeline: motion pre-filter -> person detection (YOLO) -> face detection (Haar)."""

import sys

import cv2


class CameraDetector:
    WARMUP_FRAMES = 20   # background model needs a few frames before motion is meaningful

    def __init__(self, config):
        self.cfg = config
        self.cap = self._open(config["camera_index"])
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.bg_sub = cv2.createBackgroundSubtractorMOG2(
            history=300, varThreshold=40, detectShadows=False)
        self.yolo = None
        self.persons = []
        self.faces = []
        self.frame = None
        self.motion = False
        self._frames_seen = 0
        self._cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    @staticmethod
    def _open(index):
        if sys.platform.startswith("win"):
            backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
        else:
            backends = [cv2.CAP_ANY]
        for backend in backends:
            cap = cv2.VideoCapture(index, backend)
            if cap.isOpened():
                ok, _ = cap.read()
                if ok:
                    return cap
            cap.release()
        raise RuntimeError(
            "Cannot open camera. Close other apps using it (Zoom/Teams), "
            "check Windows Privacy > Camera, or try camera_index 1 in config.json.")

    def load_model(self):
        if self.yolo is None:
            from ultralytics import YOLO
            print("Loading YOLO model (first run downloads ~6 MB)...")
            self.yolo = YOLO(self.cfg.get("yolo_model", "yolov8n.pt"))

    def read_frame(self):
        ok, frame = self.cap.read()
        if not ok:
            return None
        self.frame = frame
        return frame

    def detect_motion(self, frame):
        small = cv2.resize(frame, (320, 240))
        mask = self.bg_sub.apply(small)
        self._frames_seen += 1
        if self._frames_seen <= self.WARMUP_FRAMES:
            self.motion = False
            return False
        self.motion = cv2.countNonZero(mask) > self.cfg["motion_sensitivity"]
        return self.motion

    def detect_persons(self, frame):
        self.load_model()
        results = self.yolo.predict(frame, classes=[0], imgsz=416,
                                    conf=self.cfg["person_confidence"], verbose=False)
        out = []
        if results and results[0].boxes is not None:
            for b in results[0].boxes:
                x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
                out.append((x1, y1, x2, y2, float(b.conf[0])))
        self.persons = out
        return out

    def detect_faces(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self._cascade.detectMultiScale(gray, 1.2, 5, minSize=(60, 60))
        self.faces = [tuple(int(v) for v in f) for f in faces]
        return self.faces

    def release(self):
        self.cap.release()
