"""Filesystem layout and the job outcome log."""

import hashlib
import json
import time
from pathlib import Path


class Storage:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.inbox = self.root / "inbox"
        self.gcode = self.root / "gcode"
        self.previews = self.root / "previews"
        for d in (self.inbox, self.gcode, self.previews):
            d.mkdir(parents=True, exist_ok=True)
        self.jobs_log = self.root / "jobs.log"
        # Exists while Pipeline.start is staging a job. The watcher runs in a
        # separate process and consults it before a deferred power-off.
        self.start_marker = self.root / "start.lock"

    def start_in_progress(self, max_age_s: int = 900) -> bool:
        """True while a start is staging a job (marker present and fresh).

        The age bound keeps a marker orphaned by a killed process from
        holding the printer on forever.
        """
        try:
            return time.time() - self.start_marker.stat().st_mtime < max_age_s
        except OSError:
            return False

    @staticmethod
    def file_hash(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()[:16]

    def log_job(self, **fields) -> None:
        fields.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        with open(self.jobs_log, "a") as f:
            f.write(json.dumps(fields) + "\n")
