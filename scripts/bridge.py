"""Grok Bot Bridge. Python 3.11+ standard library only."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import sys

HOST = "api2.cursor.sh"
URL = re.compile(r"https://api2\.cursor\.sh(/automations/webhook/[a-zA-Z0-9_-]+)")
SOURCE = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
ID = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z-[0-9a-f]{4,32}"
REPLY = re.compile(rf"({ID})_r(?!0+-)([0-9]{{2,6}})-(progress|question|final)\.md")
TASK = re.compile(r"to-(" + SOURCE +
                  r")_\d{4}-\d\d-\d\d_[\w.-]+\.md")


def valid_source(value):
    # "claude" belongs to the original claude-code inbox.
    return (isinstance(value, str) and len(value) <= 48 and value not in ("auto", "claude")
            and re.fullmatch(SOURCE, value) is not None)


def resolve_source(value, root=None):
    if value == "auto":
        # Installation identity, never executable availability or inherited session flags.
        root = root or Path(__file__).resolve().parents[1]
        marker = root / ".grokbot-bridge.json"
        if marker.is_file():
            value = json.loads(marker.read_text(encoding="utf-8"))["source"]
        else:
            cache = Path("plugins/cache/grokbot-bridge/grokbot-bridge")
            hints = set()
            for host, variable, default in (("codex", "CODEX_HOME", ".codex"),
                                            ("claude-code", "CLAUDE_CONFIG_DIR", ".claude")):
                home = Path(os.environ.get(variable) or Path.home() / default)
                if home.is_absolute() and root.parent == (home / cache).resolve():
                    hints.add(host)
            if len(hints) != 1:
                raise ValueError
            value = hints.pop()
    if not valid_source(value):
        raise ValueError
    return value


def credentials():
    names = ("GROKBOT_WEBHOOK_URL", "GROKBOT_WEBHOOK_KEY")
    url, key = (os.environ.get(name) for name in names)
    # Never combine a process override with a credential from another scope.
    if os.name == "nt" and url is None and key is None:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
                url, key = (winreg.QueryValueEx(env, name)[0] for name in names)
        except OSError:
            raise ValueError from None
    match = URL.fullmatch(url or "")
    if not match or not re.fullmatch(r"[!-~]+", key or ""):
        raise ValueError
    return match[1], key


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


def record(meta, status, reserve=False):
    with journal() as stream:
        if reserve and meta["id"] in operations():
            raise ValueError("ID already reserved")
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
                    result[row["id"]] = {"source": source, "http": status}
            except (ValueError, RecursionError):
                continue
    return result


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
        rows.append(dict(id=op, **info, state=state, replies=[p[2] for p in parts]))
    return {"tasks": sorted(tasks), "operations": rows}


def new_id():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ-") + secrets.token_hex(12)


def send(source, command, files, dry_run=False, op=None):
    if op is not None and not re.fullmatch(ID, op):
        raise ValueError
    source = resolve_source(source)
    if not command.strip() or any(not re.fullmatch(
            r"https://(?:drive|docs)\.google\.com/[^\s]+", f) for f in files):
        raise ValueError
    if dry_run:
        print(json.dumps(dict(source=source, files=len(files), dryRun=True)))
        return 0
    path, key = credentials()
    if any(key in value or path in value for value in [command, *files]):
        raise ValueError
    now = datetime.now(timezone.utc)
    op = op or new_id()
    meta = dict(id=op, source=source, sentAt=now.isoformat())
    body = json.dumps(dict(**meta, command=command, files=files), ensure_ascii=False).encode()
    # Persist unknown before POST, even if the process is killed during delivery.
    try:
        record(meta, None, reserve=True)
    except ValueError:
        print("ID unavailable. Check history. No request sent.", file=sys.stderr)
        return 1
    print("ID", op, flush=True)
    conn = http.client.HTTPSConnection(HOST, timeout=30)
    try:
        conn.request("POST", path, body, {"Authorization": "Bearer " + key,
                     "Content-Type": "application/json; charset=utf-8"})
        status = conn.getresponse().status
    except (OSError, http.client.HTTPException):
        print("Delivery unknown. Check chat and outbox. Do not retry.", file=sys.stderr)
        return 1
    finally:
        conn.close()
    try:
        record(meta, status)
    except OSError:
        print("History unavailable. Keep the ID. Do not retry automatically.", file=sys.stderr)
    print("HTTP", status, flush=True)
    return 0 if status and 200 <= status < 300 else 1


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help.\n")


def main():
    parser = Parser()
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("doctor")
    cmds.add_parser("new-id")
    cmds.add_parser("drive")
    outgoing = cmds.add_parser("send")
    outgoing.add_argument("--source", required=True, help="Client slug or auto")
    outgoing.add_argument("--dry-run", action="store_true")
    outgoing.add_argument("--id")
    outgoing.add_argument("command", help="Use - to read from stdin")
    outgoing.add_argument("files", nargs="*")
    incoming = cmds.add_parser("inbox")
    incoming.add_argument("--source", required=True, help="Client slug or auto")
    incoming.add_argument("--id")
    listing = incoming.add_mutually_exclusive_group(required=True)
    listing.add_argument("--directory", type=Path)
    listing.add_argument("--local", action="store_true")
    listing.add_argument("--json", action="store_true", help="JSON filename array on stdin")
    listing.add_argument("--stdin", action="store_true", help="One Drive filename per line")
    args = parser.parse_args()
    if args.action in ("send", "inbox"):
        try:
            args.source = resolve_source(args.source)
        except (ValueError, OSError, KeyError, TypeError):
            parser.exit(2, "Unknown or invalid client. Pass an explicit --source slug.\n")
    if args.action == "new-id":
        print(new_id())
    elif args.action == "drive":
        print(local_drive())
    elif args.action == "doctor":
        credentials()
        print("Configuration valid. Offline check only. History entries:", len(operations()))
    elif args.action == "send":
        command = sys.stdin.read() if args.command == "-" else args.command
        return send(args.source, command, args.files, args.dry_run, args.id)
    else:
        if args.id and not re.fullmatch(ID, args.id):
            raise ValueError
        if args.local:
            args.directory = local_drive() / "outbox"
        if args.directory:
            names = (p.name for p in args.directory.iterdir() if not p.is_symlink() and p.is_file())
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
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        sys.exit("Check webhook configuration, input, Drive links and history permissions. "
                 "If an ID appeared, verify delivery before retrying.")
