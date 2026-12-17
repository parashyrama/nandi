"""Short, read-only Graphify context for the local Nandi project."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
_UNAVAILABLE = "Graphify snapshot missing or stale. Inspect live source and refresh with tools/refresh_nandi_map.py.\n"


def _revision(root):
    return subprocess.check_output(
        ["git", "-C", str(root), "log", "-1", "--format=%H"],
        text=True, timeout=3, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).strip()


@lru_cache(maxsize=1)
def _index(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Graph and revision differ")
    graph = json.loads(raw)
    sources = {node["id"]: node.get("source_file") for node in graph["nodes"]}
    neighbors = {}
    for edge in graph["edges"]:
        left, right = sources.get(edge["source"]), sources.get(edge["target"])
        if left and right and left != right:
            neighbors.setdefault(left, set()).add(right)
            neighbors.setdefault(right, set()).add(left)
    return set(sources.values()), neighbors


def graph_context(root, request):
    if not root or Path(root).resolve() != ROOT:
        return ""
    try:
        folder = ROOT / "data/dev-tools"
        state = json.loads((folder / "revision.json").read_bytes())
        branch = subprocess.check_output(
            ["git", "-C", str(ROOT), "branch", "--show-current"], text=True,
            stderr=subprocess.DEVNULL, timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).strip()
        if branch != state["branch"] or _revision(ROOT) != state["commit"]:
            return _UNAVAILABLE
        paths, neighbors = _index(folder / "nandi-graph.json", state["graph_sha256"])
        files = state["files"]
        for name, digest in files.items():
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                return _UNAVAILABLE
        names = {n for n in files if n in paths and re.fullmatch(r"[\w./-]+", n)}
        words = set(re.findall(r"[a-z]{3,}", request.lower())) - {"the", "and", "for", "test", "tests"}
        def score(name):
            parts = re.findall(r"[a-z]{3,}", Path(name).stem.lower())
            return sum(any(w.rstrip("s") == part.rstrip("s") for w in words) for part in parts)
        matches = sorted(filter(score, names), key=lambda n: (-score(n), n.startswith("tests/"), n))[:4]
        related = sorted({p for n in matches for p in neighbors.get(n, set()) if p in names} - set(matches))[:5]
        return (
            f"Graphify snapshot ({len(names)} mapped files, partial coverage). Verify against live source. "
            f"Matches: {', '.join(matches) or 'none'}. "
            f"Linked files: {', '.join(related) or 'none'}. "
            "Project timeline: docs/NANDI_MASTER_TIMELINE.md.\n"
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        return _UNAVAILABLE
