"""Durable desktop inbox. Only acknowledge audio after an atomic local save."""
import hashlib
import io
import os
import re
import threading
from pathlib import Path

from . import recordings


class RecordingInbox:
    def __init__(self, folder):
        self.folder = Path(folder) / "recordings"
        self.notes = Path(folder) / "follow-ups"
        self.lock = threading.RLock()
        self.jobs = {}
        self.active = False
        for path in sorted(self.folder.glob("*.audio"), key=lambda p: p.stat().st_mtime):
            key = path.stem
            if re.fullmatch("[0-9a-f]{24}", key):
                failed = path.with_suffix(".error")
                state = "ready" if self.note(key).exists() else "failed" if failed.exists() else "queued"
                self.jobs[key] = (state, failed.read_text(encoding="utf8") if state == "failed" else "")
        self.start()

    def note(self, key):
        return self.notes / f"follow-up-{key}.txt"

    def save(self, stream, size):
        if not 0 < size <= recordings.LIMIT:
            return {"error": "Choose a file up to 32 MB."}
        body = stream.read(size)
        if len(body) != size:
            return {"error": "Transfer incomplete. Send the recording again."}
        key = hashlib.sha256(body).hexdigest()[:24]
        with self.lock:
            if key not in self.jobs:
                path = self.folder / f"{key}.audio"
                temp = path.with_suffix(".part")
                try:
                    self.folder.mkdir(parents=True, exist_ok=True)
                    with temp.open("wb") as output:
                        output.write(body)
                        output.flush()
                        os.fsync(output.fileno())
                    temp.replace(path)
                except OSError:
                    return {"error": "PC could not save the recording. Check free space and retry."}
                self.jobs[key] = ("ready" if self.note(key).exists() else "queued", "")
            self.start()
            return self.status(key)

    def start(self):
        with self.lock:
            if not self.active and any(s == "queued" for s, _ in self.jobs.values()):
                self.active = True
                threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while True:
            with self.lock:
                key = next((k for k, (s, _) in self.jobs.items() if s == "queued"), None)
                if not key:
                    self.active = False
                    return
                self.jobs[key] = ("transcribing", "")
            def report(detail):
                with self.lock:
                    self.jobs[key] = ("transcribing", detail)

            path = self.folder / f"{key}.audio"
            try:
                path.with_suffix(".error").write_text(
                    "Processing was interrupted. Check storage, then retry to resume.", encoding="utf8")
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest()[:24] != key:
                    raise OSError("Saved recording checksum mismatch")
                result = recordings.import_recording(self.notes, io.BytesIO(data), len(data), progress=report)
                error = result.get("error", "").replace("Nothing saved.", "No transcript created.")
            except OSError:
                error = "Recording storage unavailable. Reconnect the drive and retry."
            except Exception:
                error = "Could not process the saved audio."
            with self.lock:
                self.jobs[key] = ("failed" if error else "ready", error)
                try:
                    if error:
                        path.with_suffix(".error").write_text(error, encoding="utf8")
                    else:
                        path.with_suffix(".error").unlink(missing_ok=True)
                except OSError:
                    pass

    def retry(self, key):
        with self.lock:
            if self.jobs.get(key, ("",))[0] == "failed":
                try:
                    (self.folder / f"{key}.error").unlink(missing_ok=True)
                except OSError:
                    self.jobs[key] = ("failed", "Recording drive unavailable. Reconnect it and retry.")
                    return
                self.jobs[key] = ("queued", "")
                self.start()

    def status(self, key):
        with self.lock:
            if key not in self.jobs:
                return {"error": "Recording not found."}
            state, detail = self.jobs[key]
            result = dict(job=key, state=state, detail=detail)
            if state == "ready":
                try:
                    result["review"] = self.note(key).read_text(encoding="utf8")[:12000]
                except OSError:
                    result.update(state="failed", detail="Transcript unavailable.")
            return result

    def rows(self):
        with self.lock:
            return [dict(job=k, state=s, detail=d, number=i)
                    for i, (k, (s, d)) in reversed(list(enumerate(self.jobs.items(), 1)))]
