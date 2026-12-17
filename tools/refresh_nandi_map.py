"""Run Graphify locally against the canonical source manifest."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
out = root / "data/dev-tools"
sys.path.insert(0, str(out / "lib"))
from graphify.extract import extract
from graphify.build import build_from_json


def git(*args):
    return subprocess.check_output(["git", "-C", root, *args], text=True).rstrip()


def main():
    assert Path(git("rev-parse", "--show-toplevel")).resolve() == root
    names = git("ls-files").splitlines() + [
        "mobile/Main.java", "mobile/test.cjs", "memory/mobile_link.py", "memory/recordings.py", "memory/recording_worker.py",
        "conversation/contact_edits.py", "conversation/capabilities.py", "tests/test_capabilities.py", "conversation/contact_lookup.py", "tests/test_contact_lookup.py", "qt/contact_review.py", "tests/test_contact_review.py", "memory/recall.py", "tests/test_recall.py", "development/graph_context.py", "tests/test_graph_context.py", "memory/recording_inbox.py", "tests/test_recording_inbox.py", "tests/test_mobile_link.py", "tests/test_recordings.py", "tools/rebuild_public_database.py", "tests/test_public_database.py", "tools/refresh_nandi_map.py"]
    files = sorted({root / p for p in names if p.endswith((".py", ".java", ".cjs"))
                    and not set(Path(p).parts) & {"data", "vendor", ".venv", "node_modules", "build", "dist"}
                    and (root / p).is_file() and (root / p).resolve().is_relative_to(root)})
    state = dict(branch=git("branch", "--show-current"), commit=git("rev-parse", "HEAD"),
                 dirty=git("status", "--porcelain").splitlines(),
                 files={p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    raw = extract(files, root=root, cache_root=out, parallel=False)
    graph = build_from_json(raw, directed=True, root=root)
    assert len(graph) > 100 and graph.number_of_edges() > 100
    for name, data in [("nandi-graph", raw), ("revision", state)]:
        temp = out / (name + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        if name == "nandi-graph":
            state["graph_sha256"] = hashlib.sha256(temp.read_bytes()).hexdigest()
        temp.replace(out / (name + ".json"))
    print(state["branch"], state["commit"], len(files), len(graph), graph.number_of_edges())


if __name__ == "__main__":
    main()
