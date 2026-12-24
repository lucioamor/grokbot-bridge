import json
import os
import subprocess
import sys
import unittest
import unittest.mock
from unittest.mock import patch

import test_features
from test_features import bridge, vault, URL


class TestInbox(unittest.TestCase):
    # Same isolated home, fake network and captured output, without rerunning those tests.
    setUp = test_features.TestFeatures.setUp
    reply = test_features.TestFeatures.reply
    sent_body = test_features.TestFeatures.sent_body

    def run_cli(self, *args):
        self.output.seek(0)
        self.output.truncate()
        code = bridge.main(list(args))
        return code, self.output.getvalue()

    def request(self, **options):
        op = bridge.new_id()
        bridge.send("codex", "private text", [], op=op, **options)
        return op

    def test_title_stays_local(self):
        op = self.request(title="Launch plan")
        self.assertNotIn("title", self.sent_body())
        self.assertEqual(bridge.operations()[op]["title"], "Launch plan")
        self.assertNotIn("private text", bridge.history().read_text())
        for bad in ("", "x" * 81, "a\x1b[2Jb", "two\nlines", "mock-only"):
            with self.assertRaises(ValueError):
                self.request(title=bad)
        self.assertEqual(self.client.request.call_count, 1)

    def test_short_ids(self):
        first, second = "2026-01-01T000000Z-abcdef111111", "2026-01-02T000000Z-abcdef222222"
        for op in (first, second):
            self.request_with(op)
        self.assertEqual(bridge.expand_id("abcdef1"), first)
        self.assertEqual(bridge.expand_id(first), first)
        for unclear in ("abcdef", "ffffff"):
            with self.assertRaises(bridge.Blocked):
                bridge.expand_id(unclear)
        for invalid in ("abc", "../x", "latest"):
            with self.assertRaises(ValueError):
                bridge.expand_id(invalid)

    def request_with(self, op):
        bridge.send("codex", "test", [], op=op)

    def test_list_and_last(self):
        bridge.save_drive(self.outbox.parent)
        old, new = "2026-01-01T000000Z-aaaaaa111111", "2026-01-02T000000Z-bbbbbb222222"
        bridge.send("codex", "test", [], op=old, title="Old one")
        bridge.send("codex", "test", [], op=new)
        self.reply(old, 1, "final", "old answer")
        code, text = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertLess(text.index("bbbbbb"), text.index("aaaaaa"))
        self.assertIn("Old one", text)
        self.assertNotIn("aaaaaa", self.run_cli("list", "--open")[1])
        self.assertEqual(self.run_cli("last")[0], 2)
        self.reply(new, 1, "question", "which\x1b[2J one?")
        code, text = self.run_cli("last")
        self.assertEqual(code, 3)
        self.assertIn("untrusted", text)
        self.assertNotIn("\x1b", text)
        self.assertEqual(json.loads(self.run_cli("list", "--json")[1])[1]["id"], old)

    def test_list_without_drive_and_empty_last(self):
        self.request()
        self.assertIn("local history only", self.run_cli("list")[1])
        with self.assertRaises(bridge.Blocked):
            bridge.main(["last"])

    def test_reply_continues_with_the_same_bot(self):
        bridge.save_drive(self.outbox.parent)
        other = "https://api2.cursor.sh/automations/webhook/research"
        with patch.dict(os.environ, GROKBOT_WEBHOOK_URL_RESEARCH=other,
                        GROKBOT_WEBHOOK_KEY_RESEARCH="second-mock"):
            first = self.request(bot="research")
            code, _ = self.run_cli("reply", bridge.suffix(first), "Use option B", "--timeout", "0")
        self.assertEqual(code, 2)
        self.assertEqual(self.client.request.call_count, 2)
        self.assertEqual(self.client.request.call_args.args[1], "/automations/webhook/research")
        self.assertEqual(self.sent_body()["replyTo"], first)
        self.assertNotEqual(self.sent_body()["id"], first)

    def test_watch_reports_once_across_restarts(self):
        op, events = bridge.new_id(), []
        def watch(source="codex", **options):
            events.clear()
            return bridge.watch(source, self.outbox, events.append, timeout=0, **options)
        self.reply(op, 1, "progress")
        self.reply(op, 3, "final")
        (self.outbox / "to-codex_2026-01-01_review.md").write_text("x")
        self.assertEqual(watch(), 0)
        self.assertEqual([e.get("sequence") for e in events], [1, 3, None])
        self.assertEqual((events[1]["state"], events[1]["missing"]), ("incomplete", [2]))
        watch()
        self.assertEqual(events, [])
        self.reply(op, 2, "progress")  # The late file completes the request.
        self.assertEqual(watch(op=op), 0)
        self.assertEqual([(e["sequence"], e["state"]) for e in events], [(2, "final")])
        self.assertEqual(watch(op=op), 0)
        self.assertEqual(events, [])
        watch("claude-code")  # Each client keeps its own place.
        self.assertEqual(len(events), 3)
        self.reply(op, 4, "final")
        self.assertEqual(watch(op=op), 4)
        self.client.request.assert_not_called()

    def test_watch_repeats_rather_than_loses(self):
        op, events = bridge.new_id(), []
        self.reply(op, 1, "final")
        with self.assertRaises(KeyboardInterrupt):
            bridge.watch("codex", self.outbox, unittest.mock.Mock(side_effect=KeyboardInterrupt), timeout=0)
        bridge.watch("codex", self.outbox, events.append, timeout=0)
        self.assertEqual(len(events), 1)
        (self.home / "cursor-codex.json").write_text("{broken")
        bridge.watch("codex", self.outbox, events.append, timeout=0)
        self.assertEqual(len(events), 2)
        self.assertEqual(list(self.home.glob("tmp*")), [])

    def test_watch_survives_sync_outage(self):
        op, events = bridge.new_id(), []
        self.reply(op, 1, "final")
        name = f"{op}_r01-final.md"
        with patch.object(bridge.time, "sleep"), \
                patch.object(bridge, "listing", side_effect=[[], OSError(), [name]]):
            self.assertEqual(bridge.watch("codex", self.outbox, events.append, op, timeout=30), 0)
        self.assertEqual(len(events), 1)
        with self.assertRaises(OSError):
            bridge.watch("codex", self.home / "absent", events.append, timeout=0)

    def test_watch_huge_sequence(self):
        events = []
        self.reply(bridge.new_id(), 999999, "final")
        bridge.watch("codex", self.outbox, events.append, timeout=0)
        self.assertEqual(len(events[0]["missing"]), 20)

    def init(self, answers, secrets=(), bot=None):
        answers, secrets = iter(answers), iter(secrets)
        with patch.object(bridge, "drive_candidates", return_value=[]):
            return bridge.init(bot, say=lambda _: next(answers), secret=lambda _: next(secrets))

    def test_init_from_scratch_then_resume(self):
        saved = {}
        # A named profile, so the developer's own saved variables are never read.
        bot = "init-test"
        del os.environ["GROKBOT_NO_KEYCHAIN"]
        with patch.object(vault, "available", return_value=True), \
                patch.object(vault, "load", side_effect=saved.get), \
                patch.object(vault, "save", side_effect=saved.__setitem__):
            # Interrupted at the Drive step: credentials survive.
            with self.assertRaises(bridge.Blocked):
                self.init(["relative"], [URL, "typed-secret"], bot)
            self.assertEqual(saved[bot]["key"], "typed-secret")
            self.assertEqual(self.init(["n", str(self.outbox.parent), ""], bot=bot), 0)
            self.assertEqual(self.init(["n", "n", "n"], bot=bot), 0)
        self.assertEqual(bridge.local_drive(), self.outbox.parent)
        self.assertNotIn("typed-secret", self.output.getvalue())
        self.client.request.assert_not_called()

    def test_init_live_test_needs_a_yes(self):
        bridge.save_drive(self.outbox.parent)
        op = bridge.new_id()
        self.reply(op, 1, "final", "PONG")
        with patch.object(bridge, "new_id", return_value=op):
            self.assertEqual(self.init(["n", "yes"]), 0)
        self.client.request.assert_called_once()
        self.assertIn("PONG", self.output.getvalue())

    def test_init_explains_bad_environment(self):
        os.environ["GROKBOT_WEBHOOK_KEY"] = ""
        with self.assertRaises(bridge.Blocked):
            self.init([])

    def test_init_refuses_agents(self):
        script = [sys.executable, "-I", bridge.__file__]
        for command in ("init", "setup"):
            result = subprocess.run([*script, command], stdin=subprocess.DEVNULL, capture_output=True,
                                    text=True, timeout=20)
            self.assertEqual(result.returncode, 1)
            self.assertIn("interactive terminal", result.stderr)

    def test_drive_candidates(self):
        path = self.home / "Library/CloudStorage/GoogleDrive-x/My Drive/!Grok Bot"
        (path / "outbox").mkdir(parents=True)
        self.assertEqual(bridge.drive_candidates(self.home, windows=False), [path])


if __name__ == "__main__":
    unittest.main()
