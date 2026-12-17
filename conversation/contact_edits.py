"""Local contact changes. A proposal expires on topic, session or card change."""
from dataclasses import dataclass, field
import re
import time

from .contact_lookup import normalize
from ..memory.recordings import normalize_digits


FIELDS = {
    "name": "name", "full name": "name", "নাম": "name",
    "phone": "phone", "number": "phone", "phone number": "phone",
    "mobile number": "phone", "নম্বর": "phone", "ফোন নম্বর": "phone",
    "area": "area", "location": "area", "district": "area", "এলাকা": "area",
    "job": "activity", "work": "activity", "occupation": "activity", "পেশা": "activity",
    "availability": "availability", "available": "availability", "সময়": "availability",
    "source": "source", "introducer": "source", "note": "notes", "observation": "notes",
    "নোট": "notes", "পর্যবেক্ষণ": "notes",
}
FIELD = "|".join(sorted(FIELDS, key=len, reverse=True))
OWNER = r"(?:(?:the |this |selected )?(?:contact|contract|card)(?:'s)?|his|her|their|this person's|তার|ওনার)"
COMMAND = re.compile(
    rf"(?:(?:change|set|update|edit|correct)\s+)?"
    rf"(?:(?:{OWNER}|(?P<name>.+?)'s)\s+)?(?:the )?(?P<key>{FIELD})(?=$|[ :=])"
    rf"(?:\s+(?:to|is|as|হবে|হলো)\s+|\s*[:=]\s*|\s+)?(?P<value>.*)", re.I)
NOTE = re.compile(r"(?:(?:add|make|save|record|write down) (?:a |an )?)?"
                  r"(?:note|observation|নোট|পর্যবেক্ষণ)(?: for ([^:]+):| that| করো| রাখো)?[ :,-]+(.+)", re.I)
FACT = re.compile(r"(.+?) (lives in|is from|works as|is available|will be available|থাকেন) (.+)", re.I)
CONFIRM = {"save", "save it", "save changes", "confirm", "confirm changes", "yes save it", "সেভ করো", "সংরক্ষণ করো"}
CANCEL = {"cancel", "cancel it", "discard", "never mind", "no", "বাতিল", "বাতিল করো"}


@dataclass
class Proposal:
    session: str
    key: str
    revision: str
    owner: str
    selected: bool
    expires: float
    changes: dict = field(default_factory=dict)
    awaiting: str = ""


class ContactEditor:
    def __init__(self, book):
        self.book = book
        self.pending = None

    def respond(self, session, request):
        try:
            return self._respond(session, request)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.pending = None
            return "I couldn’t safely read or save the contact. Check local storage and try again."

    def _respond(self, session, request):
        text = re.sub(r"^(?:(?:hey |okay )?nandi[, ]+|please |can you |could you )+", "",
                      request.strip().replace("’", "'"), flags=re.I).strip(" .!?।")
        simple = normalize(text)
        draft, self.pending = self.pending, None
        if draft and draft.session != session:
            draft = None
        if draft and simple in CANCEL:
            return "Cancelled. The contact is unchanged."
        if draft and time.monotonic() > draft.expires:
            return "That edit expired. Please tell me the change again."
        if draft and simple in CONFIRM:
            if draft.awaiting or not draft.changes:
                return "Nothing saved. Please give the complete change again."
            problem = self.book.commit_edit(draft)
            return problem or f"Saved the changes to {draft.owner}."
        if draft and simple == "yes":
            self.pending = draft
            return "Say save changes to confirm, or cancel."
        if re.search(r"\b(?:legal|agreement|clause|signed|lease|payment|terms|lawyer|pdf)\b", simple) and "contract" in simple:
            return None
        visible = self.book.visible and self.book.workspace == "contacts"
        if re.match(r"^(?:what|where|when|who|why|how|is|does|show|find|tell|read|call|open|lookup)\b", simple):
            return None
        if draft and (self.book.dirty or (draft.selected and (
                not visible or self.book.selected != draft.key))):
            return "The selected card changed or has unsaved edits. Nothing saved."
        correction = re.fullmatch(r"(?:no[, ]+)?(?:actually|i meant|make that|correction|না)[,: ]+(.+)", text, re.I)
        note = NOTE.fullmatch(text)
        fact = FACT.fullmatch(text)
        cmd = COMMAND.fullmatch(text)
        target = ""
        if draft and correction:
            key = draft.awaiting or next(reversed(draft.changes))
            value = correction[1]
            revised = COMMAND.fullmatch(value)
            if revised and revised["name"]:
                return "Please repeat the full change for the intended person. Nothing saved."
            if revised and revised["value"]:
                key, value = FIELDS[revised["key"].lower()], revised["value"]
        elif (visible or draft) and re.match(
                r"^(?:he|she|they) (?:prefers?|asked|requested|seems?|needs?|wants?|said|might|may|is interested|is unavailable|is busy) ",
                simple):
            key, value = "notes", text
        elif note and (visible or draft or note[1]):
            target, key, value = note[1] or "", "notes", note[2]
        elif fact and (visible or draft or simple.startswith("contact ")):
            target = re.sub("^contact ", "", fact[1], flags=re.I)
            if target.lower() in ("he", "she", "they", "this person", "তিনি"):
                target = ""
            verb = fact[2].lower()
            key = "availability" if "available" in verb else "activity" if verb == "works as" else "area"
            value = fact[3]
        elif cmd and (visible or draft or cmd["name"] or re.search(r"\b(?:contact|contract|his|her|their)\b", simple)):
            target, key, value = re.sub("^contact ", "", cmd["name"] or "", flags=re.I), FIELDS[cmd["key"].lower()], cmd["value"]
            if simple in {"area map", "contact map", "phone recordings", "phone recording", "phone status"} or (simple.startswith("phone ") and not re.match(r"phone (?:number|is|to|\d)", simple)):
                return None
        elif draft and draft.awaiting and len(text) <= 100 and not request.rstrip().endswith("?"):
            key, value = draft.awaiting, text
        elif simple in {"edit contact", "change contact", "edit this contact", "edit this contract", "edit contact details"}:
            return "Choose a card and say change the area to Dhaka, or add a note followed by your observation."
        else:
            return None
        if key != "notes" and re.search(r"\b(?:and|then) (?:change|set|update|his|her|their|the|add|phone|name|area)\b", value, re.I):
            return "Please give one field at a time. Nothing saved."
        if self.book.dirty:
            return "Save or undo the unsaved card changes first. I haven’t changed anything."
        if not draft:
            if not target and not visible:
                return "Open the person’s card in Communication or tell me their name first."
            data = self.book.read()
            people = [p for p in data["people"] if not p["archived"]]
            if target:
                matches = [p for p in people if normalize(p["name"]) == normalize(target)]
            else:
                matches = [p for p in people if p["id"] == self.book.selected]
            if len(matches) != 1 or not matches[0]["name"].strip():
                return "I need one matching saved contact. Open the right card and repeat the change."
            person = matches[0]
            draft = Proposal(session, person["id"], data["revision"], person["name"],
                             not target, time.monotonic() + 120)
        elif target and normalize(target) != normalize(draft.owner):
            return "That is a different person. Nothing saved. Repeat the change for the intended contact."
        if not value.strip() and key != "phone" and not draft.changes and not re.match(
                r"^(?:change|set|update|edit|correct|add|record) ", simple):
            return None
        if key == "phone":
            value = re.sub(r"[\s().,-]", "", normalize_digits(value))
            if not re.fullmatch(r"\+?[0-9]{7,15}", value):
                value = ""
        value = value.strip()
        if not value or value.lower() in {"is", "as", "to", "হবে", "হলো"} or len(value) > (1200 if key == "notes" else 160):
            draft.awaiting = key
            self.pending = draft
            return f"What {key} should I use for {draft.owner}? Nothing saved yet."
        draft.awaiting = ""
        if key == "notes" and key in draft.changes and not correction:
            value = draft.changes[key] + "\n" + value
        draft.changes.pop(key, None)
        draft.changes[key] = value
        self.pending = draft
        summary = ". ".join(
            f"{k} " + (" ".join(v) if k == "phone" else v)
            for k, v in draft.changes.items()
        )
        return f"For {draft.owner}: {summary}. Say save changes, correct it or cancel."
