from datetime import datetime, timezone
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
import install_skills
import mcp_server
import vault

URL = "https://api2.cursor.sh/automations/webhook/test"


class TestFeatures(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.outbox = self.home / "!Grok Bot" / "outbox"
        self.outbox.mkdir(parents=True)
        env = patch.dict(os.environ, GROKBOT_HOME=temp.name, GROKBOT_WEBHOOK_URL=URL,
                         GROKBOT_WEBHOOK_KEY="mock-only", GROKBOT_NO_KEYCHAIN="1")
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("GROKBOT_SEND_DISABLED", None)
        os.environ.pop("GROKBOT_MAX_PER_HOUR", None)
        http = patch.object(bridge.http.client, "HTTPSConnection")
        self.client = http.start().return_value
        self.client.getresponse.return_value.status = 200
        self.addCleanup(http.stop)
        self.output = io.StringIO()
        for redirect in (redirect_stdout, redirect_stderr):
            context = redirect(self.output)
            context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)

    def reply(self, op, number, kind, text="body"):
        (self.outbox / f"{op}_r{number:02}-{kind}.md").write_text(text, encoding="utf-8")

    def sent_body(self):
        return json.loads(self.client.request.call_args.args[2])

    def test_ask_states_and_single_post(self):
        bridge.save_drive(self.outbox.parent)
        for kinds, state, expected in [
                (["final"], "final", 0), (["question"], "question", 3),
                ([], "pending", 2), (["progress"], "progress", 2),
                (["final", "progress"], "conflict", 4), ([None, "final"], "incomplete", 2)]:
            op = bridge.new_id()
            for i, kind in enumerate(kinds, 1):
                if kind:
                    self.reply(op, i, kind, "answer")
            self.client.reset_mock()
            result, code = bridge.ask("codex", "test", [], op=op, timeout=0)
            self.client.request.assert_called_once()
            self.assertEqual((result["id"], result["state"], code), (op, state, expected))
            self.assertEqual(result["text"], "answer" if expected in (0, 3) else None)
            self.assertEqual(bool(result.get("timedOut")), expected == 2)
            self.assertTrue(result["untrusted"])

    def test_ask_ambiguous_post_and_duplicate(self):
        self.client.getresponse.side_effect = TimeoutError()
        result, code = bridge.ask("cli", "test", [], background=True)
        self.assertEqual((result["state"], code), ("unconfirmed", 4))
        self.assertIsNone(bridge.operations()[result["id"]]["http"])
        with self.assertRaises(bridge.Blocked):
            bridge.ask("cli", "test", [], background=True, op=result["id"])
        self.client.request.assert_called_once()

    def test_ask_unavailable_drive(self):
        with self.assertRaises(bridge.Blocked):
            bridge.ask("cli", "test", [])
        self.client.request.assert_not_called()
        bridge.save_drive(self.outbox.parent)
        with patch.object(bridge, "wait", side_effect=OSError):
            result, code = bridge.ask("cli", "test", [])
        self.assertEqual((result["state"], code), ("read-error", 4))
        self.assertIn(result["id"], bridge.operations())
        self.client.request.assert_called_once()

    def test_source_preferences(self):
        self.assertEqual(bridge.resolve_source(None, self.home), "cli")
        (self.home / "source.json").write_text('{"source":"custom"}')
        self.assertEqual(bridge.resolve_source(None, self.home), "custom")
        cache = self.home.resolve() / "plugins/cache/grokbot-dock/grokbot-dock/0.7.0"
        with patch.dict(os.environ, CODEX_HOME=str(self.home)):
            self.assertEqual(bridge.resolve_source(None, cache), "codex")
            self.assertEqual(bridge.resolve_source("explicit", cache), "explicit")

    def test_mcp_ask(self):
        bridge.save_drive(self.outbox.parent)
        op = bridge.new_id()
        self.reply(op, 1, "final", "hello")
        with patch.object(bridge, "new_id", return_value=op):
            text, failed = mcp_server.call("codex", "grokbot_ask", {"command": "test", "timeout": 0})
        self.assertFalse(failed)
        self.assertEqual(json.loads(text)["text"], "hello")
        self.client.request.assert_called_once()
        self.client.getresponse.return_value.status = 503
        text, failed = mcp_server.call("codex", "grokbot_ask", {"command": "test", "async": True})
        self.assertTrue(failed)
        self.assertEqual(json.loads(text)["state"], "unconfirmed")

    def test_delivery_results(self):
        for status, expected in ((200, "delivered"), (401, "refused"), (302, "refused"),
                                 (503, "unconfirmed")):
            self.client.getresponse.return_value.status = status
            bridge.send("codex", "test", [])
            self.assertIn("RESULT " + expected, self.output.getvalue())
        self.client.request.side_effect = TimeoutError()
        self.output.truncate(0)
        self.assertEqual(bridge.send("codex", "test", []), 1)
        self.assertIn("RESULT unconfirmed", self.output.getvalue())

    def test_wait_exit_codes(self):
        op = bridge.new_id()
        bridge.send("codex", "test", [], op=op)
        self.assertEqual(bridge.wait("codex", self.outbox, op, timeout=0)[1], 2)
        self.reply(op, 1, "progress")
        self.assertEqual(bridge.wait("codex", self.outbox, op, timeout=0)[1], 2)
        self.reply(op, 2, "question")
        self.assertEqual(bridge.wait("codex", self.outbox, op, timeout=0)[1], 3)
        self.reply(op, 3, "final")
        self.assertEqual(bridge.wait("codex", self.outbox, op, timeout=0)[1], 0)
        self.reply(op, 4, "progress")
        self.assertEqual(bridge.wait("codex", self.outbox, op, timeout=0)[1], 4)

    def test_wait_polls_until_reply(self):
        op = bridge.new_id()
        with patch.object(bridge.time, "sleep", side_effect=lambda _: self.reply(op, 1, "final")):
            row, code = bridge.wait("codex", self.outbox, op, timeout=30)
        self.assertEqual((row["state"], code), ("final", 0))

    def test_read_orders_and_caps(self):
        op = bridge.new_id()
        self.reply(op, 2, "final", "done é")
        self.reply(op, 1, "progress", "x" * (bridge.MAX_REPLY_BYTES + 5))
        result = bridge.read("codex", self.outbox, op)
        self.assertTrue(result["untrusted"])
        self.assertEqual([r["kind"] for r in result["replies"]], ["progress", "final"])
        self.assertTrue(result["replies"][0]["truncated"])
        self.assertEqual(result["replies"][1]["text"], "done é")
        for invalid in ("../x", "latest"):
            with self.assertRaises(ValueError):
                bridge.read("codex", self.outbox, invalid)

    def test_wait_and_read_cli(self):
        op = bridge.new_id()
        self.reply(op, 1, "question", "which one?")
        (self.home / "drive.json").write_text(json.dumps({"root": str(self.outbox.parent)}))
        script = [sys.executable, "-I", str(ROOT / "scripts/bridge.py")]
        waited = subprocess.run([*script, "wait", op, "--source", "codex", "--timeout", "0"],
                                capture_output=True, cwd=self.home)
        self.assertEqual(waited.returncode, 3)
        output = subprocess.check_output([*script, "read", op, "--source", "codex"], cwd=self.home)
        self.assertEqual(json.loads(output)["replies"][0]["text"], "which one?")

    def test_reply_to(self):
        first = bridge.new_id()
        bridge.send("codex", "test", [], op=first)
        second = bridge.new_id()
        bridge.send("claude-code", "more", [], op=second, reply_to=first)
        self.assertEqual(self.sent_body()["replyTo"], first)
        self.assertEqual(bridge.operations()[second]["replyTo"], first)
        with self.assertRaises(ValueError):
            bridge.send("codex", "more", [], reply_to="yesterday")

    def test_named_bots_never_mix(self):
        other = "https://api2.cursor.sh/automations/webhook/research"
        with patch.dict(os.environ, {"GROKBOT_WEBHOOK_URL_RESEARCH_BOT": other,
                                     "GROKBOT_WEBHOOK_KEY_RESEARCH_BOT": "second-mock"}):
            op = bridge.new_id()
            bridge.send("codex", "test", [], op=op, bot="research-bot")
            _, path, body, headers = self.client.request.call_args.args
            self.assertEqual(path, "/automations/webhook/research")
            self.assertEqual(headers["Authorization"], "Bearer second-mock")
            self.assertNotIn("bot", json.loads(body))
            self.assertEqual(bridge.operations()[op]["bot"], "research-bot")
            os.environ.pop("GROKBOT_WEBHOOK_KEY_RESEARCH_BOT")
            with self.assertRaises(ValueError):
                bridge.send("codex", "test", [], bot="research-bot")
        with self.assertRaises(ValueError):
            bridge.send("codex", "test", [], bot="../x")

    def test_hourly_limit_and_kill_switch(self):
        os.environ["GROKBOT_MAX_PER_HOUR"] = "2"
        self.assertEqual([bridge.send("codex", "t", []) for _ in range(3)], [0, 0, 1])
        self.assertEqual(self.client.request.call_count, 2)
        os.environ["GROKBOT_MAX_PER_HOUR"] = "junk"
        self.assertEqual(bridge.hourly_limit(), bridge.MAX_PER_HOUR)
        os.environ["GROKBOT_SEND_DISABLED"] = "1"
        self.assertEqual(bridge.send("codex", "t", []), 1)
        self.assertEqual(self.client.request.call_count, 2)
        self.assertEqual(bridge.send("codex", "t", [], dry_run=True), 0)

    def test_old_rows_do_not_count_toward_limit(self):
        rows = {"a": {"sentAt": "2020-01-01T00:00:00+00:00"}, "b": {}, "c": {"sentAt": "bad"},
                "d": {"sentAt": datetime.now(timezone.utc).isoformat()}}
        self.assertEqual(bridge.recent_sends(rows), 1)

    def test_credential_order(self):
        stored = {"url": URL, "key": "from-keychain"}
        del os.environ["GROKBOT_WEBHOOK_URL"], os.environ["GROKBOT_WEBHOOK_KEY"]
        del os.environ["GROKBOT_NO_KEYCHAIN"]
        with patch.object(vault, "load", return_value=stored):
            self.assertEqual(bridge.find_credentials(), (URL, "from-keychain", "keychain"))
            os.environ["GROKBOT_WEBHOOK_KEY"] = "process"
            self.assertEqual(bridge.find_credentials(), (None, "process", "environment"))
            with self.assertRaises(ValueError):
                bridge.credentials()

    def test_setup_saves_without_echo(self):
        saved = {}
        answers = iter([URL, "typed-secret"])
        os.environ["GROKBOT_WEBHOOK_KEY"] = "typed-secret"
        with patch.object(vault, "available", return_value=True), \
                patch.object(vault, "save", side_effect=saved.__setitem__):
            self.assertEqual(bridge.setup(ask=lambda _: next(answers)), 0)
        self.assertEqual(saved, {"default": {"url": URL, "key": "typed-secret"}})
        self.assertNotIn("typed-secret", self.output.getvalue())

    def test_setup_rejects_bad_values_and_paths(self):
        with patch.object(vault, "available", return_value=True), \
                patch.object(vault, "save") as save:
            with self.assertRaises(bridge.Blocked):
                bridge.setup(ask=lambda _: "https://example.com/hook")
            save.assert_not_called()
        for path in ("relative", str(self.home)):
            with self.assertRaises(bridge.Blocked):
                bridge.setup(drive=path)
        self.assertEqual(bridge.setup(drive=str(self.outbox.parent)), 0)
        self.assertEqual(bridge.local_drive(), self.outbox.parent)

    def test_doctor_names_next_step(self):
        os.environ["GROKBOT_WEBHOOK_KEY"] = ""
        self.assertEqual(bridge.doctor(), 1)
        self.assertIn("Next:", self.output.getvalue())

    def test_upgrade_from_050(self):
        folder = self.home / "skills/grokbot"
        new = {"scripts/vault.py", "scripts/mcp_server.py"}
        current = install_skills.bundle()
        with patch.object(install_skills, "bundle",
                          return_value={k: v for k, v in current.items() if k not in new}):
            install_skills.install(folder, "antigravity")
        install_skills.install(folder, "antigravity")
        for name in new:
            self.assertEqual((folder / name).read_bytes(), current[name])
        output = subprocess.check_output(
            [sys.executable, "-I", str(folder / "scripts/mcp_server.py"), "--source", "auto"],
            input=b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n', cwd=self.home)
        self.assertEqual(json.loads(output)["result"], {})

    def test_upgrade_keeps_a_foreign_file(self):
        folder = self.home / "skills/grokbot"
        current = install_skills.bundle()
        with patch.object(install_skills, "bundle",
                          return_value={k: v for k, v in current.items() if k != "scripts/vault.py"}):
            install_skills.install(folder, "antigravity")
        (folder / "scripts/vault.py").write_text("mine")
        with self.assertRaises(ValueError):
            install_skills.install(folder, "antigravity")
        self.assertEqual((folder / "scripts/vault.py").read_text(), "mine")

    def test_mcp_protocol(self):
        (self.home / "drive.json").write_text(json.dumps({"root": str(self.outbox.parent)}))
        messages = [
            {"id": 1, "method": "initialize", "params": {}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/list"},
            {"id": 3, "method": "tools/call",
             "params": {"name": "grokbot_send", "arguments": {"command": "hi"}}},
            {"id": 4, "method": "tools/call",
             "params": {"name": "grokbot_read", "arguments": {"id": "bad"}}},
            {"id": 5, "method": "nope"},
        ]
        incoming = [json.dumps(dict(jsonrpc="2.0", **m)) for m in messages] + ["{broken"]
        stream = io.BytesIO()
        mcp_server.serve("codex", incoming, stream)
        answers = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual([a["id"] for a in answers], [1, 2, 3, 4, 5, None])
        self.assertEqual(len(answers[1]["result"]["tools"]), 5)
        self.assertIn("RESULT delivered", answers[2]["result"]["content"][0]["text"])
        self.assertTrue(answers[3]["result"]["isError"])
        self.assertEqual(answers[4]["error"]["code"], -32601)
        self.assertNotIn("mock-only", stream.getvalue().decode())


if __name__ == "__main__":
    unittest.main()
