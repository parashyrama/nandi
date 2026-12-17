import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from genie_assistant.development import graph_context as graph


class GraphContextTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        folder = self.root / "data/dev-tools"
        folder.mkdir(parents=True)
        self.folder = folder
        files = {}
        nodes = []
        for name in ["recordings.py", "phone.py"]:
            (self.root / name).write_bytes(b"test")
            files[name] = hashlib.sha256(b"test").hexdigest()
            nodes.append(dict(id=name, source_file=name))
        raw = json.dumps(dict(nodes=nodes, edges=[dict(source="phone.py", target="recordings.py")])).encode()
        (folder / "nandi-graph.json").write_bytes(raw)
        (folder / "revision.json").write_text(json.dumps(dict(
            branch="main", commit="main", files=files, graph_sha256=hashlib.sha256(raw).hexdigest())))
        for patcher in [patch.object(graph, "ROOT", self.root),
                        patch.object(graph.subprocess, "check_output", return_value="main")]:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_linked_sources_and_project_isolation(self):
        text = graph.graph_context(self.root, "fix recording")
        self.assertIn("recordings.py", text)
        self.assertIn("phone.py", text)
        self.assertEqual(graph.graph_context(self.folder, "recording"), "")

    def test_changed_source(self):
        (self.root / "phone.py").write_bytes(b"changed")
        self.assertIn("stale", graph.graph_context(self.root, "recording"))

    def test_wrong_branch_or_missing_index(self):
        with patch.object(graph.subprocess, "check_output", return_value="other"):
            self.assertIn("stale", graph.graph_context(self.root, "phone"))
        (self.folder / "nandi-graph.json").unlink()
        self.assertIn("stale", graph.graph_context(self.root, "phone"))
