import numpy as np

from core.config import DEFAULTS
from core.event_manager import EventManager


class FakeCamera:
    def __init__(self):
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)
        self.persons = []
        self.faces = []


def make(**over):
    cfg = dict(DEFAULTS)
    cfg.update(persistence_frames=3, cooldown_seconds=60, watching_seconds=0)
    cfg.update(over)
    alerts = []
    mgr = EventManager(cfg, lambda *a: alerts.append(a))
    return mgr, alerts


def run(mgr, cam, n):
    res = None
    for _ in range(n):
        res = mgr.process_frame(cam)
    return res


def test_no_one_is_normal():
    mgr, alerts = make()
    risk, others, owners = run(mgr, FakeCamera(), 5)
    assert risk == 0 and not alerts


def test_person_triggers_warning_once_with_cooldown():
    mgr, alerts = make(exclude_owner=False)
    cam = FakeCamera()
    cam.persons = [(400, 100, 500, 400, 0.9)]
    risk, others, _ = run(mgr, cam, 6)
    assert risk == 2 and len(others) == 1
    assert len(alerts) == 1          # cooldown blocks repeats


def test_audio_plus_facing_is_high():
    mgr, alerts = make(exclude_owner=False)
    mgr.gaze.facing_camera = lambda f, b: (True, 1.0)
    mgr.set_audio(True)
    cam = FakeCamera()
    cam.persons = [(400, 100, 500, 400, 0.9)]
    risk, _, _ = run(mgr, cam, 4)
    assert risk == 3


def test_audio_only_is_awareness_no_alert():
    mgr, alerts = make()
    mgr.set_audio(True)
    risk, _, _ = run(mgr, FakeCamera(), 3)
    assert risk == 1 and not alerts


def test_owner_is_excluded():
    mgr, alerts = make()
    cam = FakeCamera()
    cam.persons = [(220, 100, 420, 470, 0.9)]       # centered person
    cam.faces = [(280, 120, 80, 80)]                 # face inside, near center
    risk, others, owners = run(mgr, cam, 5)
    assert risk == 0 and not others and len(owners) == 1 and not alerts


def test_second_person_not_excluded_when_owner_present():
    mgr, alerts = make()
    cam = FakeCamera()
    cam.persons = [(220, 100, 420, 470, 0.9), (500, 150, 620, 450, 0.8)]
    cam.faces = [(280, 120, 80, 80)]
    risk, others, owners = run(mgr, cam, 5)
    assert len(owners) == 1 and len(others) == 1 and risk >= 2


def test_zone_filters_people():
    mgr, alerts = make(exclude_owner=False, zone=[0, 0, 100, 100])
    cam = FakeCamera()
    cam.persons = [(400, 100, 500, 400, 0.9)]       # outside zone
    risk, others, _ = run(mgr, cam, 5)
    assert risk == 0 and not others
