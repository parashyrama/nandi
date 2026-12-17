"""Read-only discovery shared by voice and typed turns. No Qt calls from workers."""
from collections import Counter
from dataclasses import dataclass
import re

from ..memory.recall import recall_filters
from .contact_lookup import lookup_settings, normalize


@dataclass(frozen=True)
class Capability:
    label: str
    aliases: tuple[str, ...]
    operations: str

    def matches(self, text):
        return any(" " + normalize(alias) + " " in f" {text} " for alias in self.aliases + (self.label,))


DIRECTORY = {
    "chat": Capability("Chat", ("voice", "dictation"), "type, speak, replay"),
    "contacts": Capability("Contact cards", ("contact", "contacts", "phonebook", "কন্টাক্ট", "যোগাযোগ"), "review people, propose local edits and notes, confirm before saving"),
    "map": Capability("Area map", ("communication", "communications", "communicational", "contact map", "ম্যাপ"), "group contacts by reported area, not live location"),
    "recordings": Capability("Phone & recordings", ("recording", "recordings", "transcription", "transcripts", "রেকর্ডিং"), "pair phone, check local transcription and review notes"),
    "memory": Capability("Memory", ("memories", "knowledge"), "search saved facts and indexed turns"),
    "history": Capability("History", ("chat history", "chats"), "recall past conversations by date or topic"),
    "development": Capability("Development", ("development tasks", "development queue"), "inspect project tasks and progress"),
    "tasks": Capability("Tasks", ("task queue",), "review assistant queue"),
    "projects": Capability("Project integrations", ("atlas", "marketing", "projects"), "review connected projects and reports"),
    "community_ai": Capability("Facebook inbox", ("community ai",), "review conversations and reply options"),
    "trading": Capability("Kuberas Lotus", ("trading",), "inspect trading workspace"),
    "local_models": Capability("Local models", ("ollama",), "review model installations"),
    "providers": Capability("Providers", ("provider",), "configure model access"),
    "settings": Capability("Settings", ("backups",), "review preferences and backup controls"),
    "git_backup": Capability("Git backup", ("git backups",), "review code backups"),
    "prompts": Capability("Prompt library", ("prompts",), "browse prompts"),
    "navigation": Capability("All tools", ("navigation",), "browse screens"),
    "console": Capability("Live console", ("console",), "view activity"),
    "development_history": Capability("Development history", (), "review previous runs"),
}
LEGAL = set("legal signed sign signing agreement agreements lawyer lease nda penalty document pdf clause terms payment law lawsuit breach binding employment rental draft review enforce termination চুক্তি".split())
FOLLOW = {"find it", "find that", "find them", "show me", "show it", "show them", "yes", "look it up", "check it", "খুঁজে দেখ", "দেখাও"}


class CapabilityDirectory:
    def __init__(self, book=None, tasks=None, memory=None):
        self.book = book
        self.tasks = tasks
        self.memory = memory
        self.inbox = None

    def active(self):
        key = getattr(self.book, "workspace", "")
        return key if key in DIRECTORY else None

    def recordings(self):
        if self.inbox is None:
            return "Recording status is unavailable."
        try:
            counts = Counter(row["state"] for row in self.inbox.rows())
            allowed = ("queued", "transcribing", "ready", "failed")
            if counts.keys() - set(allowed):
                return "Recording status is unavailable."
            return "Phone recordings: " + (", ".join(f"{counts[k]} {k}" for k in allowed if counts[k]) or "no inbox jobs") + "."
        except (OSError, RuntimeError, KeyError, ValueError, TypeError):
            return "Recording status is unavailable."

    def describe(self, key):
        item = DIRECTORY[key]
        line = f"{item.label}: {item.operations}."
        if key == "recordings":
            return line + " " + self.recordings()
        if key in ("map", "contacts") and (self.book is None or not self.book.path.is_file()):
            return line + " Contact access unavailable."
        if key in ("history", "memory") and self.memory is None:
            return line + " Memory access unavailable."
        if key == "development" and self.tasks is None:
            return line + " Task access unavailable."
        return line

    def context(self):
        key = self.active()
        active = DIRECTORY[key].label if key else "unknown"
        return ("Nandi desktop directory (features only, not permission or proof of access). "
                f"Workspace: {active}. Never claim execution without a result. "
                + " ".join(self.describe(k) for k in DIRECTORY))

    def answer(self, request, turns):
        """Return local reply and a bounded topic token for this session only."""
        text = normalize(request)
        tokens = set(text.split())
        previous = (getattr(turns[-1], "metadata", {}) or {}).get("directory_topic") if turns else None
        active = self.active()
        if re.search(r"\b(where|how)\b.*\b(save|store|keep|saved|stored|located)\b.*\b(memory|memories|chats|conversations|data)\b|\bwhere\b.*\b(memory|memories|chats)\b.*\b(saved|stored|kept)\b", text):
            return ("I save chats, summaries, the search index and knowledge in the local SQLite file "
                    "data/genie_assistant.db by default. Voice archives, contact cards and phone recordings "
                    "are separate. See docs/conversation_memory.md for paths and overrides.", "memory")
        if recall_filters(request) is not None:
            return None, "history"
        if text in {"memory sources", "what memory sources do you have"}:
            text = "memory"
        if re.fullmatch(r"(?:hey )?(?:nandi )?(?:what (?:tools|features|screens|capabilities|workspaces|memory sources)(?: do you have| are available| can you use)?|what can you do|list (?:your |all )?(?:tools|features|screens)|show (?:me )?your tools)", text):
            return ("Desktop features include " + ", ".join(i.label for i in DIRECTORY.values()) +
                    ". Ask about a screen to check its functions. External connections may be unavailable.", "directory")
        if active in {"map", "recordings"} and text in {"what are we doing", "where are we", "what are we working on"}:
            return self.describe(active), "communication" if active == "map" else "recordings"
        if re.search(r"\b(?:what (?:screen|workspace|view|tab) (?:is open|is active|am i on|are we on)|what am i looking at|where am i in nandi|what s on my screen|which screen is open)\b", text):
            return (("Current workspace: " + self.describe(active)) if active else
                    "The current workspace is unavailable. I can’t see your screen.", "screen")
        if text in {"what is the status of my recordings", "what about the recordings", "are the recordings ready", "what about recordings"}:
            return self.recordings(), "recordings"
        if text in FOLLOW and previous is None and turns:
            # Permit a short follow-up to a clarification from an older app version.
            last = turns[-1]
            reply = normalize(getattr(last, "text", ""))
            if (getattr(last, "speaker", "") == "assistant" and "contact" in reply
                    and "contract" in reply and " or " in reply and "?" in last.text):
                previous = "clarify"
        if text in FOLLOW and previous in {"clarify", "communication", "contacts", "map", "recordings", "development", "memory"}:
            if previous == "clarify" and text == "yes":
                return "Which one, contact cards or a legal agreement?", "clarify"
            text = {"clarify": "contacts", "communication": "communication map recordings",
                    "development": "development tasks"}.get(previous, previous)
            tokens = set(text.split())
        contract = bool(tokens & {"contract", "contracts"})
        if previous == "clarify" and text in {"the legal one", "legal contract", "a legal contract", "legal", "agreement"}:
            return "Which agreement do you mean? I can’t identify a legal document from a contact list.", None
        if (previous in {"clarify", "contacts", "communication"}
                and tokens & {"contact", "contacts", "phonebook"}
                and re.search(r"(?:meant |mean |not (?:the |a )?contract )(?:the |my )?(?:contact|phonebook)|contacts? instead", text)):
            return self.cards(), "contacts"
        if contract and tokens & LEGAL and not ("not a legal" in text or "not the contract" in text):
            return None, "legal"
        if contract and re.search(r"\b(?:not contacts?|not the contact list|i meant (?:a |the )?contract)\b", text):
            return None, "legal"
        if tokens & {"implement", "refactor", "debug", "redesign", "programming", "code"}:
            return None, None
        matches = {k for k, v in DIRECTORY.items() if v.matches(text)}
        communication = "map" in matches or ("map" in tokens and bool(matches & {"contacts", "recordings"} or active == "map"))
        if contract and not communication and not matches & {"contacts", "recordings"}:
            if re.search(r"\b(?:can you see|do you see|can you find|find|see|do you have|can you access) (?:the |my |that )?contracts?(?: now)?$", text):
                return "Do you mean the contact list in Communication or a legal contract?", "clarify"
            if not tokens & ({"button", "gui", "people", "phone", "names", "active"} | set(lookup_settings(self.book).get("source", ()))):
                return None, "legal"
        if re.match(r"^(?:search (?:my )?(?:chats|history|memory)|what did we|what do you remember about)", text):
            return None, "history"
        if text in {"what is on the map", "what s on the map", "how many contacts are there", "how many contacts do i have", "how many contacts are on the map"}:
            return self.cards(), "communication"
        if communication and ("recordings" in matches or contract or text in {"communication", "communication map", "area map", "map", "contact map", "what is on the map", "show me the map"}):
            cards = self.cards()
            return ("Communication includes the Area map, Review cards and Phone & recordings. "
                    + cards + " " + self.recordings(), "communication")
        if "recordings" in matches and (tokens & {"status", "ready", "failed", "queued", "transcribing", "how", "many", "see", "check", "find", "my", "uploaded", "finished", "done"} or text in {"recording", "recordings", "phone recordings"}):
            return self.recordings(), "recordings"
        if "development" in matches and (text in {"development tasks", "development queue"} or
                re.fullmatch(r"(?:what(?: s| is| are)? |show |check |list |how many |any )?(?:my |the |our )?(?:current |pending )?development (?:tasks|task queue|queue)(?: status| pending| are pending| do i have)?", text)):
            if self.tasks is None:
                return "Development task access is unavailable.", "development"
            try:
                reply = self.tasks.snapshot()
            except (OSError, RuntimeError, ValueError):
                return "Development task access is unavailable.", "development"
            if reply.startswith("Development task access is unavailable"):
                reply = "Development task access is unavailable."
            return reply, "development"
        if text in {"memory", "memory sources", "what memory sources do you have", "what can you remember"}:
            return ("I can search saved facts and conversation history. A separate voice archive is optional. "
                    "Contact cards and recording notes are separate local sources." if self.memory is not None
                    else "Memory access is unavailable."), "memory"
        if text in {"what is on the contact map", "what is on my map", "how many areas are mapped", "what contacts are on the map"}:
            return self.cards() + " Areas are reported locations, not live positions.", "communication"
        if matches and re.match(r"^(?:what (?:is|are|can i do (?:in|with))|tell me about|do you have|where is|how do i use) ", text):
            subject = re.sub(r"^(?:what (?:is|are|can i do (?:in|with))|tell me about|do you have|where is|how do i use) (?:the |your |my )?", "", text)
            matches = {k for k in matches if subject in {normalize(a) for a in (*DIRECTORY[k].aliases, DIRECTORY[k].label)}}
            if matches:
                return " ".join(self.describe(k) for k in DIRECTORY if k in matches), None
        if "contacts" in matches and (self.book is None or previous == "clarify" or text in {"contacts", "contact list", "find contacts"} or "can you see" in text):
            return self.cards(), "contacts"
        return None, None

    def cards(self):
        if self.book is None or not self.book.path.is_file():
            return "The saved contact list is unavailable."
        try:
            people = [p for p in self.book.read()["people"] if not p["archived"]]
            areas = {normalize(p["area"]) for p in people if p["area"]}
            missing = sum(not p["area"] for p in people)
            return (f"I found {len(people)} active contact entries. {len(areas)} reported areas. "
                    f"{missing} entries have no area yet.")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return "The saved contact list is unavailable."
