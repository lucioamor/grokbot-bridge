"""GrokBot Dock. Python 3.11+ standard library only."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import getpass
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time

HOST = "api2.cursor.sh"
URL = re.compile(r"https://api2\.cursor\.sh(/automations/webhook/[a-zA-Z0-9_-]+)")
SOURCE = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
ID = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z-[0-9a-f]{4,32}"
REPLY = re.compile(rf"({ID})_r(?!0+-)([0-9]{{2,6}})-(progress|question|final)\.md")
TASK = re.compile(r"to-(" + SOURCE +
                  r")_\d{4}-\d\d-\d\d_[\w.-]+\.md")
NAMES = ("GROKBOT_WEBHOOK_URL", "GROKBOT_WEBHOOK_KEY")
MAX_PER_HOUR = 30  # Grok Bot allows 200 runs per routine per hour.
MAX_REPLY_BYTES = 200_000
# wait: 0 final, 2 still pending, 3 the bot asked a question, 4 needs attention.
WAIT_EXIT = {"final": 0, "question": 3, "conflict": 4, "http-error": 4}


class Blocked(Exception):
    """A send refused locally, before any network call."""


def valid_source(value):
    # "claude" belongs to the original claude-code inbox.
    return (isinstance(value, str) and len(value) <= 48 and value not in ("auto", "claude")
            and re.fullmatch(SOURCE, value) is not None)


def valid_bot(value):
    return (isinstance(value, str) and len(value) <= 32
            and re.fullmatch(SOURCE, value) is not None)


def valid_title(value):
    return isinstance(value, str) and 0 < len(value.strip()) and len(value) <= 80 and value.isprintable()


def resolve_source(value, root=None):
    if value is None or value == "auto":
        # Installation identity, never executable availability or inherited session flags.
        root = root or Path(__file__).resolve().parents[1]
        marker = root / ".grokbot-bridge.json"
        if marker.is_file():
            value = json.loads(marker.read_text(encoding="utf-8"))["source"]
        else:
            caches = [Path("plugins/cache") / name / name for name in ("grokbot-dock", "grokbot-bridge")]
            hints = set()
            for host, variable, default in (("codex", "CODEX_HOME", ".codex"),
                                            ("claude-code", "CLAUDE_CONFIG_DIR", ".claude")):
                home = Path(os.environ.get(variable) or Path.home() / default)
                if home.is_absolute() and any(root.parent == (home / cache).resolve() for cache in caches):
                    hints.add(host)
            if not hints and value is None:
                path = history().with_name("source.json")
                value = json.loads(path.read_text("utf-8"))["source"] if path.exists() else "cli"
            elif len(hints) == 1:
                value = hints.pop()
            else:
                raise ValueError
    if not valid_source(value):
        raise ValueError
    return value


def vault():
    """The OS secret store helper that ships beside this file."""
    sys.dont_write_bytecode = True
    folder = str(Path(__file__).resolve().parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import vault as module
    return module


def find_credentials(bot=None):
    """Return (url, key, origin). Both values always come from the same place."""
    if bot is not None and not valid_bot(bot):
        raise ValueError
    suffix = "_" + bot.upper().replace("-", "_") if bot else ""
    names = [name + suffix for name in NAMES]
    url, key = (os.environ.get(name) for name in names)
    # Never combine a process override with a credential from another scope.
    if url is not None or key is not None:
        return url, key, "environment"
    if not os.environ.get("GROKBOT_NO_KEYCHAIN"):
        stored = vault().load(bot or "default")
        if stored:
            return stored.get("url"), stored.get("key"), "keychain"
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
                url, key = (winreg.QueryValueEx(env, name)[0] for name in names)
            return url, key, "user environment"
        except OSError:
            pass
    return None, None, None


def check_pair(url, key):
    match = URL.fullmatch(url or "")
    if not match or not re.fullmatch(r"[!-~]+", key or ""):
        raise ValueError
    return match[1], key


def credentials(bot=None):
    url, key, _ = find_credentials(bot)
    return check_pair(url, key)


def history():
    directory = Path(os.environ.get("GROKBOT_HOME") or Path.home() / ".claude" / "grokbot")
    if not directory.is_absolute():
        raise ValueError
    return directory / "ops.jsonl"


def local_drive():
    # Private per-user preference, never taken from the project or a message.
    path = history().with_name("drive.json")
    root = Path(json.loads(path.read_text(encoding="utf-8"))["root"])
    if not root.is_absolute() or root.name != "!Grok Bot" or not (root / "outbox").is_dir():
        raise ValueError
    return root


@contextmanager
def journal():
    """Lock only local updates. The OS releases the lock on process exit."""
    log = history()
    log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    def private(path, flags):
        return os.open(path, flags, 0o600)
    with open(log.with_suffix(".lock"), "a+b", opener=private) as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        with open(log, "a+b", opener=private) as stream:
            if stream.tell():
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b"\n":
                    stream.write(b"\n")
            yield stream
            stream.flush()
            os.fsync(stream.fileno())


def hourly_limit():
    value = os.environ.get("GROKBOT_MAX_PER_HOUR", "")
    return int(value) if re.fullmatch(r"[0-9]{1,4}", value) else MAX_PER_HOUR


def recent_sends(rows, now=None):
    now = now or datetime.now(timezone.utc)
    count = 0
    for row in rows.values():
        try:
            age = (now - datetime.fromisoformat(row["sentAt"])).total_seconds()
        except (KeyError, TypeError, ValueError):
            continue
        count += 0 <= age < 3600
    return count


def record(meta, status, reserve=False):
    with journal() as stream:
        if reserve:
            rows = operations()
            if meta["id"] in rows:
                raise ValueError("ID already reserved")
            if recent_sends(rows) >= hourly_limit():
                raise Blocked("Hourly send limit reached. No request sent. "
                              "Wait, or set GROKBOT_MAX_PER_HOUR.")
        stream.write((json.dumps(dict(**meta, http=status)) + "\n").encode())


def operations():
    path = history()
    if not path.exists():
        return {}
    result = {}
    with path.open(encoding="utf-8-sig", errors="replace") as stream:
        for line in stream:
            try:
                row = json.loads(line)
                if not isinstance(row, dict) or not re.fullmatch(ID, str(row.get("id"))):
                    continue
                source = row.get("source", "claude-code")
                status = row.get("http")
                if valid_source(source) and (status is None or type(status) is int):
                    info = {"source": source, "http": status}
                    for field, pattern in (("sentAt", r"[0-9T:.+-]{19,40}"),
                                           ("replyTo", ID), ("bot", SOURCE)):
                        if re.fullmatch(pattern, str(row.get(field))):
                            info[field] = row[field]
                    if valid_title(row.get("title")):
                        info["title"] = row["title"]
                    result[row["id"]] = info
            except (ValueError, RecursionError):
                continue
    return result


def delivery(status):
    """delivered: accepted. refused: no run. unconfirmed: check before retrying."""
    if status is None or status >= 500:
        return "unconfirmed"
    return "delivered" if 200 <= status < 300 else "refused"


def inbox(source, names, only=None):
    """Join a Drive listing with local history. Never interpret message bodies."""
    records = operations()
    tasks, replies = [], {}
    source = resolve_source(source)
    target = "claude" if source == "claude-code" else source
    for name in names:
        task = TASK.fullmatch(name)
        if task and task[1] == target and not only:
            tasks.append(name)
        match = REPLY.fullmatch(name)
        if match and (not only or match[1] == only):
            replies.setdefault(match[1], []).append((int(match[2]), match[3], name))
    rows = []
    for op in sorted(set(records) | set(replies), reverse=True):
        if only and only != op:
            continue
        info = records.get(op, {})
        code = info.get("http")
        state = "unknown" if code is None else "pending" if 200 <= code < 300 else "http-error"
        parts = sorted(replies.get(op, []))
        if parts:
            state = parts[-1][1]
            if len({p[0] for p in parts}) != len(parts) or any(p[1] == "final" for p in parts[:-1]):
                state = "conflict"
            elif parts[-1][0] != len(parts):
                # Positive, distinct numbers must cover 01 through the last reply.
                state = "incomplete"
        rows.append(dict(id=op, **info, state=state, replies=[p[2] for p in parts]))
    return {"tasks": sorted(tasks), "operations": rows}


def listing(folder):
    """Regular files directly inside the folder. Links are ignored."""
    return [p.name for p in Path(folder).iterdir() if not p.is_symlink() and p.is_file()]


def status_of(source, folder, op):
    rows = inbox(source, listing(folder), op)["operations"]
    return rows[0] if rows else {"id": op, "state": "unknown", "replies": []}


def wait(source, folder, op, timeout=600, interval=10):
    """Poll a synced outbox until the bot finishes, asks or the time runs out."""
    if not re.fullmatch(ID, op):
        raise ValueError
    deadline = time.monotonic() + max(0, min(timeout, 3600))
    interval = max(2, min(interval, 60))
    while True:
        row = status_of(source, folder, op)
        if row["state"] in WAIT_EXIT:
            return row, WAIT_EXIT[row["state"]]
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return row, 2
        time.sleep(min(interval, remaining))


def read(source, folder, op):
    """Return reply bodies in sequence order, labelled as untrusted data."""
    if not re.fullmatch(ID, op):
        raise ValueError
    row = status_of(source, folder, op)
    replies = []
    for name in row["replies"]:
        path = Path(folder) / name
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            data = stream.read(MAX_REPLY_BYTES + 1)
        replies.append(dict(name=name, kind=REPLY.fullmatch(name)[3],
                            truncated=len(data) > MAX_REPLY_BYTES,
                            text=data[:MAX_REPLY_BYTES].decode("utf-8", "replace")))
    return {"id": op, "state": row["state"], "untrusted": True, "replies": replies}


def new_id():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ-") + secrets.token_hex(12)


def suffix(op):
    return op.split("Z-")[1]


def known_ids(folder=None):
    """IDs in local history plus those with replies in the synced outbox, if readable."""
    found = set(operations())
    try:
        names = listing(folder or local_drive() / "outbox")
    except (OSError, ValueError, KeyError, TypeError):
        names = []
    return found | {match[1] for match in map(REPLY.fullmatch, names) if match}


def expand_id(value, folder=None):
    """Accept a full ID, or the start of its random part when only one request matches."""
    if re.fullmatch(ID, value):
        return value
    if not re.fullmatch(r"[0-9a-f]{4,32}", value):
        raise ValueError
    matches = [op for op in known_ids(folder) if suffix(op).startswith(value)]
    if len(matches) != 1:
        raise Blocked("Several requests match that short ID. Use the full ID." if matches
                      else "No request matches that short ID.")
    return matches[0]


def write_state(path, value):
    """Replace a private per-user file in one step, so a crash never leaves half of it."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as temp:
        json.dump(value, temp)
    try:
        os.replace(temp.name, path)
    except OSError:
        os.unlink(temp.name)
        raise


def cursor(path):
    try:
        return set(json.loads(path.read_text(encoding="utf-8"))["seen"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()  # Reporting a reply twice is safer than never reporting it.


def watch(source, folder, emit, op=None, timeout=None, interval=10):
    """Report each new reply or task once per source. Metadata only. Never sends."""
    path = history().with_name(f"cursor-{source}.json")
    deadline = None if timeout is None else time.monotonic() + max(0, timeout)
    interval = max(2, min(interval, 60))
    names, failing = listing(folder), False
    while True:
        view, seen, fresh = inbox(source, names, op), cursor(path), []
        for row in reversed(view["operations"]):
            numbers = {int(REPLY.fullmatch(name)[2]) for name in row["replies"]}
            for name in row["replies"]:
                if name in seen:
                    continue
                match = REPLY.fullmatch(name)
                event = dict(event="reply", id=row["id"], sequence=int(match[2]), kind=match[3],
                             state=row["state"], name=name)
                if row["state"] == "incomplete":
                    # Sequence numbers come from filenames, so cap what one can make us list.
                    last = min(max(numbers), 1000)
                    event["missing"] = [n for n in range(1, last) if n not in numbers][:20]
                fresh.append(event)
        if not op:
            fresh += [dict(event="task", name=name) for name in view["tasks"] if name not in seen]
        for event in fresh:
            emit(event)
        if fresh:
            # Saved after reporting: an interruption repeats events instead of losing them.
            write_state(path, {"seen": sorted(cursor(path) | {event["name"] for event in fresh})})
        if op and view["operations"] and view["operations"][0]["state"] in WAIT_EXIT:
            return WAIT_EXIT[view["operations"][0]["state"]]
        remaining = interval if deadline is None else deadline - time.monotonic()
        if remaining <= 0:
            return 2 if op else 0
        time.sleep(min(interval, remaining))
        try:
            names, failing = listing(folder), False
        except OSError:
            if not failing:
                print("Outbox unavailable. Still watching.", file=sys.stderr, flush=True)
            names, failing = [], True


def submit(source, command, files, dry_run, op, reply_to, bot, on_reserved, title=None):
    """Reserve before the sole POST. Never retry, even if delivery is ambiguous."""
    for value in (op, reply_to):
        if value is not None and not re.fullmatch(ID, value):
            raise ValueError
    if bot is not None and not valid_bot(bot):
        raise ValueError
    if source is None or title is not None and not valid_title(title):
        raise ValueError
    source = resolve_source(source)
    if not command.strip() or any(not re.fullmatch(
            r"https://(?:drive|docs)\.google\.com/[^\s]+", f) for f in files):
        raise ValueError
    extra = {}
    if reply_to:
        extra["replyTo"] = reply_to
    if dry_run:
        preview = dict(source=source, files=len(files), dryRun=True, **extra)
        if bot:
            preview["bot"] = bot
        return preview
    if os.environ.get("GROKBOT_SEND_DISABLED"):
        raise Blocked("Sending is disabled by GROKBOT_SEND_DISABLED. No request sent.")
    path, key = credentials(bot)
    if any(key in value or path in value for value in [command, *files, title or ""]):
        raise ValueError
    now = datetime.now(timezone.utc)
    op = op or new_id()
    meta = dict(id=op, source=source, sentAt=now.isoformat(), **extra)
    body = json.dumps(dict(**meta, command=command, files=files), ensure_ascii=False).encode()
    if bot:
        meta["bot"] = bot
    if title:
        meta["title"] = title  # Local label. It never leaves this computer.
    # Persist unknown before POST, even if the process is killed during delivery.
    try:
        record(meta, None, reserve=True)
    except ValueError:
        raise Blocked("ID unavailable. Check history. No request sent.") from None
    if on_reserved:
        on_reserved(op)
    conn = http.client.HTTPSConnection(HOST, timeout=30)
    try:
        conn.request("POST", path, body, {"Authorization": "Bearer " + key,
                     "Content-Type": "application/json; charset=utf-8"})
        status = conn.getresponse().status
    except (OSError, http.client.HTTPException):
        status = None
    finally:
        conn.close()
    result = dict(id=op, source=source, http=status, delivery=delivery(status))
    if status is not None:
        try:
            record(meta, status)
        except OSError:
            result["warning"] = "History unavailable. Keep the ID. Do not retry automatically."
    return result


def send(source, command, files, dry_run=False, op=None, reply_to=None, bot=None, title=None):
    try:
        result = submit(source, command, files, dry_run, op, reply_to, bot,
                        lambda ident: print("ID", ident, flush=True), title)
    except Blocked as error:
        print(error, file=sys.stderr)
        return 1
    if dry_run:
        print(json.dumps(result))
        return 0
    if "warning" in result:
        print(result["warning"], file=sys.stderr)
    if result["http"] is not None:
        print("HTTP", result["http"], flush=True)
    print("RESULT", result["delivery"], flush=True)
    if result["delivery"] == "unconfirmed":
        print("Delivery unknown. Check chat and outbox. Do not retry.", file=sys.stderr)
    return 0 if result["delivery"] == "delivered" else 1


def ask(source, command, files, *, dry_run=False, op=None, reply_to=None, bot=None,
        background=False, timeout=600, interval=10, on_reserved=None, title=None):
    if not dry_run and not background:
        try:
            folder = local_drive() / "outbox"
            listing(folder)
        except (OSError, ValueError, KeyError, TypeError):
            raise Blocked("No readable outbox. Run setup --drive or use --async. No request sent.") from None
    result = submit(source, command, files, dry_run, op, reply_to, bot, on_reserved, title)
    if dry_run:
        return result, 0
    result.update(state="pending", text=None, untrusted=True)
    if result["delivery"] != "delivered":
        result.update(state=result["delivery"], warning="Check delivery. Do not retry automatically.")
        return result, 4
    if background:
        return result, 0
    op = result["id"]
    try:
        row, code = wait(source, folder, op, timeout, interval)
        result["state"] = row["state"]
        if code == 2:
            result["timedOut"] = True
        elif code in (0, 3):
            answer = read(source, folder, op)
            if (answer["state"] != row["state"] or not answer["replies"]
                    or answer["replies"][-1]["name"] != row["replies"][-1]):
                raise OSError
            last = answer["replies"][-1]
            result.update(text=last["text"], truncated=last["truncated"])
        return result, code
    except (OSError, ValueError, KeyError, TypeError):
        result.update(state="read-error", warning="Check Drive and read this ID again. Do not resend.")
        return result, 4


def doctor(bot=None):
    """Offline checks, each with the next step. Prints no secret."""
    failed = False
    try:
        url, key, origin = find_credentials(bot)
        check_pair(url, key)
        print(f"ok    webhook credentials ({origin})")
    except (ValueError, OSError):
        failed = True
        print("FAIL  webhook credentials. Next: run `grokbot-dock setup` "
              "(or `bridge.py setup`) in your own terminal.")
    try:
        entries = len(operations())
        with journal():
            pass
        print(f"ok    history is writable ({entries} entries)")
    except (ValueError, OSError):
        failed, entries = True, 0
        print("FAIL  history. Next: check GROKBOT_HOME is an absolute, writable folder.")
    try:
        root = local_drive()
        print("ok    synced outbox found")
        if not (root / "uploads").is_dir():
            print("warn  uploads folder missing. Next: create it inside !Grok Bot for attachments.")
    except (ValueError, OSError, KeyError, TypeError):
        print("warn  no synced Drive folder; wait and read need one. Next: run "
              "`setup --drive \"<path to !Grok Bot>\"`, or read through your Drive connector.")
    if os.environ.get("GROKBOT_SEND_DISABLED"):
        print("warn  sending is disabled by GROKBOT_SEND_DISABLED.")
    if failed:
        return 1
    print("Configuration valid. Offline check only. History entries:", entries)
    return 0


def save_drive(folder):
    root = Path(folder).expanduser()
    if not root.is_absolute() or root.name != "!Grok Bot" or not (root / "outbox").is_dir():
        raise Blocked("The Drive path must be an absolute '!Grok Bot' folder that has 'outbox'.")
    write_state(history().with_name("drive.json"), {"root": str(root)})


def interactive():
    # On Windows, stdin redirected from NUL still claims to be a terminal. Check both ends.
    return sys.stdin.isatty() and sys.stdout.isatty()


def save_credentials(store, bot, ask):
    url = ask("Webhook URL: ").strip()
    key = ask("Webhook key (without 'Bearer'): ").strip()
    try:
        check_pair(url, key)
    except ValueError:
        raise Blocked("That URL or key is not a Grok Bot routine webhook. Nothing saved.") from None
    store.save(bot or "default", {"url": url, "key": key})


def setup(bot=None, drive=None, ask=getpass.getpass):
    """Store the webhook pair in the OS secret store. Values are never echoed."""
    if bot is not None and not valid_bot(bot):
        raise ValueError
    if drive:
        save_drive(drive)
        print("Synced Drive folder saved.")
        return doctor(bot)
    if ask is getpass.getpass and not interactive():
        raise Blocked("Run setup yourself in an interactive terminal. "
                      "Never paste the webhook key into an agent chat.")
    store = vault()
    if not store.available():
        raise Blocked("No OS secret store here. Set GROKBOT_WEBHOOK_URL and "
                      "GROKBOT_WEBHOOK_KEY in your environment instead.")
    save_credentials(store, bot, ask)
    print("Saved to the OS secret store. Next: merge docs/automation-instruction.md "
          "into your Grok Bot routine.")
    return doctor(bot)


def drive_candidates(home=None, windows=os.name == "nt"):
    """Usual places where Google Drive for desktop puts the folder. Only suggestions."""
    home = home or Path.home()
    roots = [home / "Google Drive", *sorted((home / "Library/CloudStorage").glob("GoogleDrive-*"))]
    if windows:
        roots.append(Path("G:/"))
    return [path for root in roots for base in (root, root / "My Drive", root / "Meu Drive")
            if ((path := base / "!Grok Bot") / "outbox").is_dir()]


def init(bot=None, say=input, secret=getpass.getpass):
    """Guided setup. Each step checks what is already done, so it can be run again."""
    if bot is not None and not valid_bot(bot):
        raise ValueError
    if say is input and not interactive():
        raise Blocked("Run init yourself in an interactive terminal. Agents can run doctor.")

    def yes(question):
        return say(question + " [y/N] ").strip().lower() in ("y", "yes", "s", "sim")

    print("1/4 Webhook")
    url, key, origin = find_credentials(bot)
    try:
        check_pair(url, key)
        ready = True
    except ValueError:
        ready = False
    if origin == "environment":
        # These override the secret store, so saving there would change nothing.
        if not ready:
            raise Blocked("The webhook environment variables are invalid. Fix or unset them, then run init again.")
        print("Using the webhook environment variables.")
    elif not ready or yes("Credentials found. Replace them?"):
        store = vault()
        if not store.available():
            raise Blocked("No OS secret store here. Set GROKBOT_WEBHOOK_URL and "
                          "GROKBOT_WEBHOOK_KEY in your environment, then run init again.")
        save_credentials(store, bot, secret)
    print("2/4 Synced Drive folder")
    try:
        current = local_drive()
    except (ValueError, OSError, KeyError, TypeError):
        current = None
    if not current or yes(f"Using {current}. Change it?"):
        chosen = next((str(path) for path in drive_candidates() if yes(f"Use {path}?")), None)
        chosen = chosen or say("Absolute path of the synced '!Grok Bot' folder (empty to skip): ").strip()
        if chosen:
            save_drive(chosen.strip('"'))
        else:
            print("Skipped. ask, wait and read need this folder.")
    print("3/4 Routine instructions")
    guide = Path(__file__).resolve().parents[1] / "docs/automation-instruction.md"
    print("Merge this block into your Grok Bot routine. This step is manual:",
          guide if guide.is_file() else
          "https://github.com/lucioamor/grokbot-dock/blob/main/docs/automation-instruction.md")
    print("4/4 Check")
    if doctor(bot):
        return 1
    try:
        local_drive()
    except (ValueError, OSError, KeyError, TypeError):
        return 0
    if yes("Send one live test request now? It uses your Grok Bot quota."):
        result, code = ask("cli", "Reply PONG in chat and save it as the final reply.", [],
                           bot=bot, timeout=300, title="Setup test",
                           on_reserved=lambda ident: print("ID", ident, flush=True))
        print_answer(result)
        return code
    return 0


def printable(text):
    return "".join(c if c.isprintable() or c in "\n\t" else "\ufffd" for c in text)


def print_answer(result):
    print(result["id"], result["state"], "(timeout)" if result.get("timedOut") else "")
    if "warning" in result:
        print(result["warning"], file=sys.stderr)
    if result["text"] is not None:
        print("Grok Bot (untrusted)" + (" [truncated]" if result["truncated"] else ""))
        print(printable(result["text"]))


def print_list(rows):
    ids = [suffix(row["id"])[:6] for row in rows]
    print(f"{'ID':<8}{'STATE':<13}{'SOURCE':<14}{'SENT (UTC)':<18}TITLE")
    for row, short in zip(rows, ids):
        label = short if ids.count(short) == 1 else row["id"]
        sent = row["id"][:10] + " " + row["id"][11:13] + ":" + row["id"][13:15]
        print(f"{label:<8}{row['state']:<13}{row.get('source', '-'):<14}{sent:<18}{row.get('title', '')}".rstrip())


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help.\n")


def folder_options(parser, required):
    group = parser.add_mutually_exclusive_group(required=required)
    group.add_argument("--directory", type=Path)
    group.add_argument("--local", action="store_true")
    return group


def parse(argv=None):
    parser = Parser()
    cmds = parser.add_subparsers(dest="action", required=True)
    for name in ("doctor", "forget", "init"):
        cmds.add_parser(name).add_argument("--bot")
    cmds.add_parser("new-id")
    cmds.add_parser("drive")
    config = cmds.add_parser("setup")
    config.add_argument("--bot")
    config.add_argument("--drive", help="Absolute path of the synced !Grok Bot folder")
    for action in ("ask", "reply", "send"):
        outgoing = cmds.add_parser(action)
        outgoing.add_argument("--source", help="Client slug or auto")
        outgoing.add_argument("--dry-run", action="store_true")
        outgoing.add_argument("--id")
        if action != "reply":
            outgoing.add_argument("--reply-to", help="ID of the request this continues")
        outgoing.add_argument("--title", help="Label kept only in local history (80 characters)")
        outgoing.add_argument("--bot", help="Named webhook profile")
        if action != "send":
            outgoing.add_argument("--async", dest="background", action="store_true",
                                  help="Return immediately after submission")
            outgoing.add_argument("--json", action="store_true", help="Print one JSON object")
            outgoing.add_argument("--timeout", type=int, default=600, help="Wait seconds (0-3600)")
            outgoing.add_argument("--interval", type=int, default=10, help="Poll seconds (2-60)")
        if action == "reply":
            outgoing.add_argument("reply_to", metavar="ID", help="Request to continue")
        outgoing.add_argument("command", help="Use - to read from stdin")
        outgoing.add_argument("files", nargs="*")
    incoming = cmds.add_parser("inbox")
    incoming.add_argument("--source", help="Client slug or auto")
    incoming.add_argument("--id")
    group = folder_options(incoming, True)
    group.add_argument("--json", action="store_true", help="JSON filename array on stdin")
    group.add_argument("--stdin", action="store_true", help="One Drive filename per line")
    for name in ("wait", "read"):
        command = cmds.add_parser(name)
        command.add_argument("id")
        command.add_argument("--source", help="Client slug or auto")
        folder_options(command, False)
        if name == "wait":
            command.add_argument("--timeout", type=int, default=600)
            command.add_argument("--interval", type=int, default=10)
    listed = cmds.add_parser("list")
    listed.add_argument("--open", action="store_true", help="Hide requests with a final reply")
    listed.add_argument("--limit", type=int, default=20)
    cmds.add_parser("last")
    watched = cmds.add_parser("watch")
    watched.add_argument("id", nargs="?")
    watched.add_argument("--timeout", type=int, help="Seconds. Default: until interrupted")
    watched.add_argument("--interval", type=int, default=10)
    watched.add_argument("--jsonl", action="store_true", help="One JSON event per line")
    for command in (listed, cmds.choices["last"], watched):
        command.add_argument("--source", help="Client slug or auto")
        folder_options(command, False)
    for name in ("list", "last"):
        cmds.choices[name].add_argument("--json", action="store_true")
    return parser, parser.parse_args(argv)


def main(argv=None):
    parser, args = parse(argv)
    folder = getattr(args, "directory", None)
    if args.action in ("wait", "read", "watch") and args.id:
        args.id = expand_id(args.id, folder)
    if getattr(args, "reply_to", None):
        args.reply_to = expand_id(args.reply_to)
    if args.action in ("ask", "reply", "send", "inbox", "wait", "read", "list", "last", "watch"):
        try:
            if args.source is None and args.action in ("read", "wait"):
                args.source = operations().get(args.id, {}).get("source")
            args.source = resolve_source(args.source)
        except (ValueError, OSError, KeyError, TypeError):
            parser.exit(2, "Unknown or invalid client. Pass an explicit --source slug.\n")
    if args.action == "new-id":
        print(new_id())
    elif args.action == "drive":
        print(local_drive())
    elif args.action == "doctor":
        return doctor(args.bot)
    elif args.action == "setup":
        return setup(args.bot, args.drive)
    elif args.action == "init":
        return init(args.bot)
    elif args.action == "forget":
        if args.bot is not None and not valid_bot(args.bot):
            raise ValueError
        removed = vault().delete(args.bot or "default")
        print("Removed from the OS secret store." if removed else "Nothing stored.")
    elif args.action in ("list", "last"):
        try:
            names = listing(folder or local_drive() / "outbox")
        except (OSError, ValueError, KeyError, TypeError):
            if folder or args.action == "last":
                raise Blocked("No readable outbox. Run setup --drive or check the folder.") from None
            names = []
            print("No synced outbox. Showing local history only, without replies.", file=sys.stderr)
        rows = inbox(args.source, names)["operations"]
        if args.action == "list":
            rows = [row for row in rows if not args.open or row["state"] != "final"][:max(0, args.limit)]
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                print_list(rows)
            return 0
        if not rows:
            raise Blocked("No requests yet.")
        answer = read(args.source, folder or local_drive() / "outbox", rows[0]["id"])
        if args.json:
            print(json.dumps(answer, indent=2))
        else:
            latest = answer["replies"][-1] if answer["replies"] else {"text": None}
            print_answer(dict(latest, id=answer["id"], state=answer["state"]))
        return WAIT_EXIT.get(answer["state"], 2)
    elif args.action == "watch":
        def emit(event):
            if args.jsonl:
                line = json.dumps(event)
            elif event["event"] == "task":
                line = "task   " + event["name"]
            else:
                line = f"reply  {event['id']}  {event['kind']}  {event['state']}"
                if event.get("missing"):
                    line += "  missing " + ", ".join(f"r{n:02}" for n in event["missing"])
            print(line, flush=True)
        try:
            return watch(args.source, folder or local_drive() / "outbox", emit, args.id,
                         args.timeout, args.interval)
        except KeyboardInterrupt:
            return 130
    elif args.action in ("ask", "reply"):
        if args.action == "reply" and args.bot is None:
            # Continue with the bot that has the context.
            args.bot = operations().get(args.reply_to, {}).get("bot")
        command = sys.stdin.read() if args.command == "-" else args.command
        try:
            result, code = ask(args.source, command, args.files, dry_run=args.dry_run, op=args.id,
                               reply_to=args.reply_to, bot=args.bot, background=args.background,
                               timeout=args.timeout, interval=args.interval, title=args.title,
                               on_reserved=lambda ident: print("ID", ident, file=sys.stderr, flush=True))
        except (Blocked, ValueError, OSError, KeyError, TypeError) as error:
            if not args.json:
                raise
            message = str(error) if isinstance(error, Blocked) else "Check input, credentials and history."
            print(json.dumps({"state": "error", "error": message}))
            return 1
        if args.json or args.dry_run:
            print(json.dumps(result))
        else:
            print_answer(result)
        return code
    elif args.action == "send":
        command = sys.stdin.read() if args.command == "-" else args.command
        return send(args.source, command, args.files, args.dry_run, args.id,
                    args.reply_to, args.bot, args.title)
    elif args.action in ("wait", "read"):
        folder = folder or local_drive() / "outbox"
        if args.action == "read":
            print(json.dumps(read(args.source, folder, args.id), indent=2))
        else:
            row, code = wait(args.source, folder, args.id, args.timeout, args.interval)
            print(json.dumps(row, indent=2))
            return code
    else:
        if args.id and not re.fullmatch(ID, args.id):
            raise ValueError
        if args.local:
            args.directory = local_drive() / "outbox"
        if args.directory:
            names = listing(args.directory)
        elif args.json:
            names = json.load(sys.stdin)
            if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
                raise ValueError
        else:
            names = (line.rstrip("\r\n") for line in sys.stdin)
        print(json.dumps(inbox(args.source, names, args.id), indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Blocked as error:
        sys.exit(str(error))
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        sys.exit("Check webhook configuration, input, Drive links and history permissions. "
                 "If an ID appeared, verify delivery before retrying.")
