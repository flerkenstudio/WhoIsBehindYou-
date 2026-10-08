"""Simple IoU-based person tracker with persistence (debounce)."""

import time


class Person:
    def __init__(self, pid, box):
        self.id = pid
        self.box = tuple(box)       # (x1, y1, x2, y2)
        self.hits = 1               # detection frames so far
        self.misses = 0             # consecutive missed frames
        self.confirmed = False
        self.facing = False
        self.last_seen = time.time()

    def center(self):
        x1, y1, x2, y2 = self.box
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    def area(self):
        x1, y1, x2, y2 = self.box
        return max(1, (x2 - x1) * (y2 - y1))


def iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / max(1, union)


class Tracker:
    """Tracks persons across frames; a person is confirmed after N hits."""

    def __init__(self, persistence_frames=5, max_misses=10, iou_threshold=0.3):
        self.persons = []
        self.next_id = 1
        self.persistence_frames = persistence_frames
        self.max_misses = max_misses
        self.iou_threshold = iou_threshold

    def has_persons(self):
        return len(self.persons) > 0

    def confirmed_persons(self):
        return [p for p in self.persons if p.confirmed]

    def reset(self):
        self.persons = []

    def update(self, boxes):
        """boxes: list of (x1, y1, x2, y2, conf). Returns confirmed persons."""
        pairs = []
        for pi, p in enumerate(self.persons):
            for bi, b in enumerate(boxes):
                s = iou(p.box, b[:4])
                if s > self.iou_threshold:
                    pairs.append((s, pi, bi))
        pairs.sort(reverse=True)

        used_p, used_b = set(), set()
        for _, pi, bi in pairs:
            if pi in used_p or bi in used_b:
                continue
            used_p.add(pi)
            used_b.add(bi)
            p = self.persons[pi]
            p.box = tuple(boxes[bi][:4])
            p.hits += 1
            p.misses = 0
            p.last_seen = time.time()

        for pi, p in enumerate(self.persons):
            if pi not in used_p:
                p.misses += 1

        for bi, b in enumerate(boxes):
            if bi not in used_b:
                self.persons.append(Person(self.next_id, b[:4]))
                self.next_id += 1

        self.persons = [p for p in self.persons if p.misses <= self.max_misses]

        for p in self.persons:
            if p.hits >= self.persistence_frames:
                p.confirmed = True
        return self.confirmed_persons()
