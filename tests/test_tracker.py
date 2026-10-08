from core.tracker import Tracker, iou


def test_iou_identical_and_disjoint():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0


def test_person_confirmed_after_n_frames():
    t = Tracker(persistence_frames=5)
    box = (100, 100, 200, 300, 0.9)
    for i in range(4):
        assert t.update([box]) == []
    confirmed = t.update([box])
    assert len(confirmed) == 1 and confirmed[0].id == 1


def test_person_pruned_after_misses():
    t = Tracker(persistence_frames=2, max_misses=3)
    t.update([(0, 0, 50, 50, 0.9)])
    for _ in range(4):
        t.update([])
    assert not t.has_persons()


def test_two_people_get_distinct_ids():
    t = Tracker(persistence_frames=1)
    out = t.update([(0, 0, 50, 50, 0.9), (300, 0, 350, 50, 0.9)])
    assert {p.id for p in out} == {1, 2}
