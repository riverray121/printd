import time
from types import SimpleNamespace

from printd.storage import Storage
from printd.watcher import Watcher


class FakePower:
    off_after_finish = True
    cooldown_nozzle_c = 50

    def __init__(self):
        self.off_calls = 0

    def off(self):
        self.off_calls += 1


class FakePipeline:
    def __init__(self, root, status):
        self.storage = Storage(root)
        self.power = FakePower()
        self._status = status

    def status(self):
        return self._status

    def snapshot(self):
        return None


class FakeNotifier:
    def __init__(self):
        self.sent = []

    def send(self, title, message, image):
        self.sent.append(title)

    def new_session(self):
        pass


def idle_status(nozzle_target=0, bed_target=0):
    return SimpleNamespace(
        state="Operational", file=None, completion=None, print_time_s=None,
        time_left_s=None, nozzle_actual=40.0, nozzle_target=nozzle_target,
        bed_actual=30.0, bed_target=bed_target,
    )


def pending_watcher(tmp_path, status):
    p = FakePipeline(tmp_path, status)
    w = Watcher(p, FakeNotifier(), {"poll_seconds": 30})
    w.first_poll = False
    w.power_off_pending = True
    return w, p


def test_cooled_idle_printer_is_powered_off(tmp_path):
    w, p = pending_watcher(tmp_path, idle_status())
    w.tick()
    assert p.power.off_calls == 1
    assert w.power_off_pending is False


def test_start_marker_holds_power_on(tmp_path):
    w, p = pending_watcher(tmp_path, idle_status())
    p.storage.start_marker.touch()
    w.tick()
    assert p.power.off_calls == 0
    assert w.power_off_pending is False


def test_stale_marker_is_ignored(tmp_path):
    s = Storage(tmp_path)
    s.start_marker.touch()
    old = time.time() - 3600
    import os
    os.utime(s.start_marker, (old, old))
    assert s.start_in_progress() is False
