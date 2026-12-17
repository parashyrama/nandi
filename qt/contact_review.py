"""Local, human-reviewed contact drafts. No provider or network access."""
import json
import os
from pathlib import Path
import re
from threading import RLock
from uuid import uuid4

from PySide6.QtCore import QObject, Slot, Signal
from ..config import build_application_paths
from ..conversation.contact_lookup import geography, area_key


def card(section=0, name="", area="", notes="", source=""):
    return dict(id=uuid4().hex, section=section, name=name, phone="", area=area, notes=notes,
                source=source, nameOK=False, phoneOK=False, areaOK=False, followed=False, archived=False)


class ContactReview(QObject):
    requested = Signal(str, bool)
    edited = Signal(str)
    dirty = False

    @Slot(bool)
    def set_dirty(self, dirty):
        self.dirty = dirty

    workspace = ""

    @Slot(str)
    def set_workspace(self, key):
        self.workspace = key

    visible = False
    selected = ""

    @Slot(str, bool)
    def focus_card(self, key, visible):
        self.selected, self.visible = key, visible

    @Slot(result="QVariantList")
    def neighbors(self):
        return json.loads(Path(__file__).with_name("region.json").read_text(encoding="utf8"))

    @Slot(result="QVariantList")
    def districts(self):
        return geography()["districts"]

    @Slot("QVariantList", result="QVariantList")
    def points(self, people):
        groups = {}
        for person in people:
            if person.get("archived"):
                continue
            key = area_key(person["area"])
            coords = geography()["areas"].get(key)
            group = groups.setdefault(key, dict(area=person["area"] or "Area needed", key=key,
                coords=coords or [], people=[], verified=0))
            group["people"].append(person)
            group["verified"] += int(person["areaOK"])
        return sorted(groups.values(), key=lambda row: (not row["coords"], row["key"]))

    @Slot(str, result=bool)
    def dial(self, key):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        for person in self.read()["people"]:
            if person["id"] == key and person["phoneOK"] and person["nameOK"] and not person["archived"]:
                number = re.sub(r"[ ()-]", "", person["phone"])
                if re.fullmatch(r"\+?[0-9]{7,15}", number):
                    return QDesktopServices.openUrl(QUrl("tel:" + number))
        return False

    def __init__(self, root=None):
        super().__init__()
        folder = Path(root) if root else build_application_paths().data_dir
        self.path = folder / "Contacts" / "contacts.json"
        self.revision = None
        self._edit_lock = RLock()

    def read(self):
        if not self.path.exists():
            return {"people": [], "sections": [], "revision": ""}
        return json.loads(self.path.read_text(encoding="utf8"))

    def write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        data["revision"] = uuid4().hex
        with temp.open("w", encoding="utf8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        temp.replace(self.path)
        self.revision = data["revision"]

    @Slot(result="QVariantMap")
    def load(self):
        try:
            data = self.read()
            self.revision = data["revision"]
            return data
        except (OSError, ValueError, KeyError):
            return {"error": "Could not read contacts. Check local storage."}

    @Slot(result="QVariantMap")
    def blank(self):
        return card()

    @Slot("QVariantMap", result=str)
    def save(self, entry):
        with self._edit_lock:
            return self._save(entry)

    def commit_edit(self, proposal):
        with self._edit_lock:
            if self.dirty:
                return "The card has unsaved changes. Nothing saved."
            if proposal.selected and (self.workspace != "contacts" or not self.visible or self.selected != proposal.key):
                return "The selected contact changed. Nothing saved."
            data = self.read()
            if data["revision"] != proposal.revision:
                return "Contacts changed during review. Please repeat the edit."
            matches = [p for p in data["people"] if p["id"] == proposal.key and not p["archived"]]
            if len(matches) != 1:
                return "The contact is unavailable. Nothing saved."
            person = matches[0]
            for key, value in proposal.changes.items():
                if key not in {"name", "area", "phone", "notes", "activity", "availability", "source"}:
                    return "Unsupported field. Nothing saved."
                if key == "notes":
                    value = "\n".join(filter(None, (person.get("notes"), value)))
                if key in {"name", "phone", "area"} and value != person.get(key):
                    person[key + "OK"] = False
                person[key] = value
            # The GUI retains its own revision until it reloads the updated cards.
            revision = self.revision
            self.write(data)
            self.revision = revision
        self.edited.emit(proposal.key)
        return ""

    def _save(self, entry):
        try:
            data = self.read()
            if self.revision != data["revision"]:
                return "Contacts changed in another window. Reopen before saving."
            if not any(entry.get(k, "").strip() for k in ("name", "phone", "area", "notes")):
                return "Enter a name, number, area or note."
            for key in ("name", "phone", "area"):
                if not entry[key].strip():
                    entry[key + "OK"] = False
            people = data["people"]
            for i, old in enumerate(people):
                if old["id"] == entry["id"]:
                    people[i] = entry
                    break
            else:
                people.append(entry)
            self.write(data)
            return ""
        except (OSError, ValueError, TypeError, KeyError):
            return "Save failed. Keep this window open and check storage."

    @Slot(str, result="QStringList")
    def numbers(self, excerpt):
        from ..memory.recordings import candidates
        text = re.sub(r"\[\d+:\d+\]|হ্যাঁ", " ", excerpt)
        text = re.sub(r"(?:ডাবল|ডাবুল|double)\s+(\S+)", r"\1 \1", text)
        return list(dict.fromkeys(row.split(" · ")[-1] for row in candidates(text)))
