import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bridge

OLD = "2026-12-23T000805Z-bf09"
URL = "https://api2.cursor.sh/automations/webhook/test"


class TestBridge(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.dict(os.environ, GROKBOT_HOME=temp.name, GROKBOT_WEBHOOK_URL=URL,
                         GROKBOT_WEBHOOK_KEY="mock-only")
        env.start()
        self.addCleanup(env.stop)
        http = patch.object(bridge.http.client, "HTTPSConnection")
        self.client = http.start().return_value
        self.addCleanup(http.stop)
        self.output = io.StringIO()
        for redirect in (redirect_stdout, redirect_stderr):
            context = redirect(self.output)
            context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)

    def test_transport(self):
        self.client.getresponse.return_value.status = 202
        for origin in bridge.CLIENTS:
            files = ["https://drive.google.com/file/d/test"]
            self.assertEqual(bridge.send(origin, "ação 🚀", files), 0)
            method, path, body, headers = self.client.request.call_args.args
            self.assertEqual((method, path), ("POST", "/automations/webhook/test"))
            self.assertEqual(headers["Authorization"], "Bearer mock-only")
            data = json.loads(body)
            self.assertEqual((data["source"], data["files"], data["command"]), (origin, files, "ação 🚀"))
            self.assertRegex(data["id"], "^" + bridge.ID + "$")
        self.assertEqual(len(bridge.operations()), 2)
        for item in ("mock-only", "command", "ação", "drive.google.com"):
            self.assertNotIn(item, bridge.history().read_text() + self.output.getvalue())

    def test_no_redirect_or_retry(self):
        for status in (302, 401, 500):
            self.client.getresponse.return_value.status = status
            self.assertEqual(bridge.send("codex", "test", []), 1)
        self.client.request.side_effect = TimeoutError()
        self.assertEqual(bridge.send("codex", "test", []), 1)
        self.assertEqual(self.client.request.call_count, 4)
        self.assertIn(None, [op["http"] for op in bridge.operations().values()])

    def test_reject(self):
        for text, files in [(" ", []), ("mock-only", []), ("x", ["https://drive.google.com.evil/test"])]:
            with self.assertRaises(ValueError):
                bridge.send("codex", text, files)
        for url in ["", URL.replace("https:", "http:"), URL.replace(".sh", ".sh.example")]:
            os.environ["GROKBOT_WEBHOOK_URL"] = url
            with self.assertRaises(ValueError):
                bridge.send("codex", "test", [])
        self.client.request.assert_not_called()

    def test_legacy_and_routing(self):
        bridge.history().write_text("broken\n" + json.dumps(dict(id=OLD, http=200, summary="private")))
        task = "to-codex_2026-12-23_example.md"
        names = [task, task.replace("codex", "claude"), OLD + "_r10-question.md", OLD + "_r02-progress.md"]
        view = bridge.inbox("codex", names)
        self.assertEqual(view["tasks"], [task])
        self.assertEqual(view["operations"][0]["state"], "question")
        self.assertEqual(view["operations"][0]["source"], "claude-code")
        self.assertNotIn("private", str(view))
        names.append(OLD + "_r11-final.md")
        self.assertEqual(bridge.inbox("claude-code", names, OLD)["operations"][0]["state"], "final")
        names.append(OLD + "_r11-progress.md")
        self.assertEqual(bridge.inbox("codex", names)["operations"][0]["state"], "conflict")

    def test_no_local_history(self):
        (self.home / (OLD + "_r01-final.md")).touch()
        result = subprocess.check_output([sys.executable, "-I", str(ROOT / "scripts/bridge.py"),
                                          "inbox", "--source", "codex", "--directory", str(self.home)],
                                         cwd=self.home)
        self.assertEqual(json.loads(result)["operations"][0]["state"], "final")

    def test_manifests(self):
        def read(path):
            return json.loads((ROOT / path).read_text(encoding="utf-8"))
        claude = read(".claude-plugin/plugin.json")
        codex = read(".codex-plugin/plugin.json")
        self.assertEqual(claude["version"], codex["version"])
        self.assertTrue((ROOT / codex["skills"] / "grokbot/SKILL.md").exists())
        self.assertEqual(read(".agents/plugins/marketplace.json")["plugins"][0]["name"], codex["name"])


if __name__ == "__main__":
    unittest.main()
