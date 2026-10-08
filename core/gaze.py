"""Facing-camera detection (Haar face inside a person box) + owner heuristic."""

import cv2


class GazeDetector:
    def __init__(self):
        self.cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    def facing_camera(self, frame, person_box):
        """Returns (facing: bool, score 0..1)."""
        x1, y1, x2, y2 = person_box
        roi = frame[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
        if roi.size == 0:
            return False, 0.0
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        faces = self.cascade.detectMultiScale(gray, 1.2, 5, minSize=(40, 40))
        if len(faces) == 0:
            return False, 0.0
        w = max(int(f[2]) for f in faces)
        person_w = max(1, x2 - x1)
        return True, min(1.0, (w / person_w) * 2.0)

    @staticmethod
    def find_owner(faces, frame_w):
        """Owner face = large and close to horizontal center of the frame."""
        best, best_score = None, None
        for (x, y, w, h) in faces:
            score = w - abs((x + w / 2) - frame_w / 2) * 0.5
            if best_score is None or score > best_score:
                best, best_score = (x, y, w, h), score
        return best
