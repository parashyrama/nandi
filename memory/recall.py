"""Local conversation recall. No model calls or generated SQL from user text."""
from datetime import date, timedelta
import re
import sqlite3


def setup_recall(db):
    db.execute("""CREATE TABLE IF NOT EXISTS conversation_summaries(
        session_id TEXT PRIMARY KEY REFERENCES conversation_sessions(id) ON DELETE CASCADE,
        through_turn INTEGER NOT NULL, summary TEXT NOT NULL)""")
    for operation in ("delete", "update"):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS clear_summary_{operation}
            AFTER {operation} ON conversation_turns BEGIN
            DELETE FROM conversation_summaries WHERE session_id=old.session_id; END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS clear_session_summary AFTER DELETE ON conversation_sessions
        BEGIN DELETE FROM conversation_summaries WHERE session_id=old.id; END""")
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='turn_search'").fetchone():
        return True
    db.execute("SAVEPOINT create_search")
    try:
        db.execute("""CREATE VIRTUAL TABLE turn_search USING fts5(
            turn_id UNINDEXED, text, tokenize="unicode61 categories 'L* N* M* Co'")""")
        db.execute("INSERT INTO turn_search SELECT id,text FROM conversation_turns")
        for operation, sql in (
            ("insert", "INSERT INTO turn_search(turn_id,text) VALUES(new.id,new.text);"),
            ("delete", "DELETE FROM turn_search WHERE turn_id=old.id;"),
            ("update", "DELETE FROM turn_search WHERE turn_id=old.id; "
                       "INSERT INTO turn_search(turn_id,text) VALUES(new.id,new.text);"),
        ):
            db.execute(f"""CREATE TRIGGER turn_search_{operation} AFTER {operation} ON conversation_turns
                BEGIN {sql} END""")
    except sqlite3.OperationalError as exc:
        db.execute("ROLLBACK TO create_search")
        if "no such module: fts5" not in str(exc).lower():
            raise
        return False
    finally:
        db.execute("RELEASE create_search")
    return True


def recall_filters(query, today=None):
    text = query.lower().strip()
    today = today or date.today()
    day = None
    match = re.search(r"\b(?:today|yesterday|\d{4}-\d{2}-\d{2})\b|আজকে|আজ(?=\s|$)|গতকালকে|গতকাল", text)
    if match:
        word = match.group()
        if word[0].isdigit():
            try:
                day = date.fromisoformat(word)
            except ValueError:
                return None
        else:
            day = today - timedelta(days=int(word.startswith(("yesterday", "গতকাল"))))
        text = (text[:match.start()] + " " + text[match.end():]).strip()
    project = None
    match = re.search(r'(?:\bproject\s*[:=]?\s+|প্রকল্প\s+)(?:"([^"]+)"|[\w.-]+)', text)
    if match:
        project = (match[1] or match.group().split()[-1]).rstrip(".")
        text = (text[:match.start()] + " " + text[match.end():]).strip()
    explicit = re.match(r"^(?:please\s+)?(?:search|find|check|look up)\s+(?:(?:my|our|the)\s+)?(?:chat history|chats?|conversations?|memory|history)\b|^(?:স্মৃতি|কথোপকথন|চ্যাট) খুঁজ\S*", text)
    question = re.search(
        r"\b(?:what|when|where|how|did|do|can|could)\b.*\b"
        r"(?:decide|decided|discuss|discussed|say|said|remember|talk|agree|recall)\b"
        r"|^recall\b|বলেছিল|কী.*(?:আলোচনা|সিদ্ধান্ত)|(?:আলোচনা|সিদ্ধান্ত).*কি", text)
    if not explicit and not ((day or project) and question):
        return None
    if explicit:
        text = text[explicit.end():]
    stop = set("what when where how did do can could please we decide decided discuss discussed say said about talk agree on i you my our in the for from with and remember recall chat history yesterday s কী কি আমরা নিয়ে নিয়ে সম্পর্কে বলেছিলাম আলোচনা করেছি সিদ্ধান্ত নিলাম করেছিলাম".split())
    terms = [w for w in re.findall(r"[a-z0-9ঀ-৿]+", text) if w not in stop and w not in {"it", "to", "was", "yesterday", "with"}]
    return " ".join(terms[:16]), day, project


_MARKERS = (
    ("Correction", r"\b(?:correction|actually|instead|i meant|change that|no,)|সংশোধন|আসলে|বরং"),
    ("Decision", r"\b(?:decided|agreed|let's|we chose|we will|use this)\b|সিদ্ধান্ত|ঠিক করেছি"),
    ("Next", r"\b(?:next|todo|pending|still need|follow up)\b|পরবর্তী|বাকি"),
    ("Goal", r"\b(?:goal|i want|we need|we want|my aim)\b|লক্ষ্য|আমি চাই"),
)


def summarize(turns):
    """Keep short, attributed excerpts rather than guessing decisions."""
    latest = {}
    for turn in turns:
        if turn.speaker != "user" or recall_filters(turn.text):
            continue
        text = " ".join(turn.text.split())[:220]
        if len(text.split()) >= 4:
            latest.setdefault("Opening", (turn.turn_index, text))
        for label, pattern in _MARKERS:
            if re.search(pattern, text, re.I):
                latest[label] = (turn.turn_index, text)
                break
        if len(text.split()) >= 4:
            latest["Recent"] = (turn.turn_index, text)
    seen = set()
    lines = []
    for label in ("Goal", "Decision", "Correction", "Next", "Opening", "Recent"):
        if label in latest and latest[label][0] not in seen:
            index, text = latest[label]
            seen.add(index)
            lines.append((index, f"{label} (user #{index}): {text}"))
    return "\n".join(line for _, line in sorted(lines))
