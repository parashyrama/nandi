"""Local contact questions shared by desktop voice and chat."""
import re
import unicodedata
from functools import lru_cache
import json
from pathlib import Path


def normalize(value):
    text = unicodedata.normalize("NFC", value.casefold())
    return " ".join(re.sub(r"[^\w\u0980-\u09ff]+", " ", text).split())


ALIASES = {normalize(k): v for k, v in {
    "উজিরপুর": "wazirpur", "uzirpur": "wazirpur", "ujirpur": "wazirpur",
    "কাশিয়ানি": "kashiani", "কাশিয়ানী": "kashiani", "kashiyani": "kashiani",
    "বরিশাল": "barisal", "barishal": "barisal", "মকশেদপুর": "muksudpur",
    "মুকসুদপুর": "muksudpur", "মাদারীপুর": "madaripur", "রংপুর": "rangpur",
    "ঢাকা": "dhaka", "খুলনা": "khulna", "গোপালগঞ্জ": "gopalganj", "চট্টগ্রাম": "chittagong",
}.items()}


@lru_cache(maxsize=1)
def geography():
    path = Path(__file__).resolve().parents[1] / "qt" / "bangladesh.json"
    return json.loads(path.read_text(encoding="utf8"))


def area_key(value):
    key = normalize(value)
    return ALIASES.get(key, key)


def words(value):
    return set(normalize(value).split())


def lookup_settings(book):
    try:
        settings = json.loads(book.path.with_name("lookup_aliases.json").read_text(encoding="utf8"))
        if isinstance(settings, dict) and isinstance(settings.get("names"), dict) and isinstance(settings.get("source"), list):
            return settings
    except (OSError, ValueError, AttributeError):
        pass
    return {}


def answer_contacts(book, request, turns):
    text = normalize(request)
    tokens = words(text)
    if tokens & {"legal", "sign", "signed", "signing", "document", "pdf", "lawyer", "payment", "agreement", "clause", "terms", "lease", "lawsuit", "চুক্তি"}:
        return None
    follow = text in {"find it", "show me", "show them", "who are they", "what about him",
                      "call him", "call her", "where is he", "where is she", "find them",
                      "what is his number", "what is her number", "খুঁজে দেখ", "দেখাও"}
    if follow and turns and getattr(turns[-1], "metadata", {}).get("contact_query"):
        text += " " + normalize(turns[-1].metadata["contact_query"])
        tokens = words(text)
    if text in {"what are we doing", "what are we working on", "where are we", "what am i looking at"} and book.visible:
        text = "selected contact"
        tokens = words(text)
    contact = bool(tokens & {"contact", "contacts", "phonebook", "পরিচিতি", "যোগাযোগ", "কন্টাক্ট", "কন্টাক্টস"})
    contract = bool(tokens & {"contract", "contracts"})
    settings = lookup_settings(book)
    source_words = set(settings.get("source", ()))
    source_query = bool(tokens & source_words)
    map_request = bool(tokens & {"map", "ম্যাপ", "মানচিত্র"})
    visible = book.visible
    if not (contact or source_query or contract or visible or map_request or
            tokens & {"call", "phone", "number", "available", "people", "who", "where", "find", "show", "open", "কোথায়", "ফোন", "নম্বর", "কারা", "কে"}):
        return None
    if tokens & {"code", "programming", "function", "implement", "debug", "refactor", "redesign", "develop"}:
        return None
    if contract and not (visible or source_query or tokens & {"gui", "button", "names", "people", "active", "act", "phone"}):
        return None
    try:
        if not book.path.is_file():
            return "The saved contact list is unavailable."
        people = [p for p in book.read()["people"] if not p["archived"]]
    except (OSError, ValueError, KeyError, TypeError):
        return "I couldn’t read the local Contacts file. Check storage and reopen Contacts."
    aliases = settings.get("names", {})
    names = tokens | {normalize(aliases[t]) for t in tokens if t in aliases}
    locations = {area_key(t) for t in tokens}
    place = [p for p in people if p["area"] and area_key(p["area"]) in locations]
    unknown_area = contact and any(term in text for term in ("without an area", "missing area", "no area", "area needed", "missing location"))
    if unknown_area:
        people = [p for p in people if not p.get("area")]
    elif contact and not place and re.search(r"\b(?:contacts|people) (?:in|near|from) ", text) and not source_query:
        return "I found no matching area in the saved contacts. Try the town or district on the card."
    named = [p for p in people if any(len(w)>=3 and w in names for w in words(p["name"]))]
    if not (contact or contract or source_query or named or
            (place and (map_request or tokens & {"people","available","who","কারা","কে"})) or (visible and
            tokens & {"selected", "person", "him", "her", "this", "here", "doing", "map", "available"})):
        return None
    if source_query:
        people = [p for p in people if words(p["source"]) & source_words]
    if named:
        people = [p for p in people if p in named]
    if place:
        people = [p for p in people if p in place]
    if visible and not (source_query or named or place or map_request) and tokens & {"selected","him","her","person","this"}:
        people = [p for p in people if p["id"] == book.selected]
    if not people:
        return "I found no matching active entry in Contacts."
    if tokens & {"open", "show", "bring", "দেখাও"}:
        book.requested.emit(people[0]["id"] if named or place else "", map_request)
    confirmed = sum(all(p[k] for k in ("phoneOK","nameOK","areaOK")) for p in people)
    if source_query and not named and not contact and tokens & {"call","number","phone","ফোন","নম্বর"}:
        return (f"This person is the introducer for {len(people)} entries. "
                "Those entries do not establish their own phone number.")
    if len(people) == 1:
        p = people[0]
        if "call" in tokens or "করো" in tokens and "ফোন" in tokens:
            book.requested.emit(p["id"], False)
            if not (p["phoneOK"] and p["nameOK"]):
                return "Please verify the name and phone number in Contacts before calling. No call was placed."
            return "I opened the contact. Review the verified number and choose Open dialer to continue."
        if tokens & {"number", "phone", "নম্বর"} and p["phoneOK"]:
            book.requested.emit(p["id"], False)
        details = [p["name"] or "Name missing", p["area"] or "Area missing",
                   "Phone verified" if p["phoneOK"] else "Phone needs checking"]
        if not p["nameOK"] or not p["areaOK"]:
            details.append("Unverified details")
        details.extend([p.get("activity") or "Work unknown",
                        "Reported availability: " + p["availability"] if p.get("availability") else "Availability unknown"])
        if tokens & {"suggest","next","follow","important","priority"}:
            details.append("Check missing details with the introducer first" if not confirmed
                           else "Follow-up marked complete" if p["followed"] else "Confirm a suitable time to talk")
        return "Contacts: " + ". ".join(details) + "."
    areas = {area_key(p["area"]) for p in people if p["area"]}
    missing = sum(not p["area"] for p in people)
    intro = "This person introduced " if source_query else "I found "
    reply = f"{intro}{len(people)} active contact entries. {confirmed} fully verified."
    if place or named or tokens & {"list","names","who","কারা"}:
        reply += " " + ", ".join(p["name"] or "Name missing" for p in people[:6]) + "."
        if "call" in tokens:
            reply += "Choose one verified person before calling."
    else:
        reply += f" {len(areas)} reported areas. {missing} entries have no area yet."
    if tokens & {"available","availability","now"}:
        reply += " A saved area does not confirm someone is there now."
    if tokens & {"suggest","next","follow","priority"}:
        reply += f" {sum(not p['followed'] for p in people)} follow-ups are open. Confirm names and numbers first."
    if "call" in tokens and not (place or named):
        reply += " Select one verified person first. No call was placed."
    return reply
