"""Grok Bot Bridge. Python 3.9+ standard library only."""
import argparse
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
CLIENTS = ("codex", "claude-code")
ID = r"\d{4}-\d{2}-\d{2}T\d{6}Z-[0-9a-f]{4,32}"
REPLY = re.compile(rf"({ID})_r([0-9]{{2,6}})-(progress|question|final)\.md")
TASK = re.compile(r"to-(codex|claude)_\d{4}-\d\d-\d\d_[\w.-]+\.md")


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
                if source in CLIENTS and (status is None or type(status) is int):
                    result[row["id"]] = {"source": source, "http": status}
            except json.JSONDecodeError:
                continue
    return result


def inbox(source, names, only=None):
    """Join a Drive listing with local history. Never interpret message bodies."""
    records = operations()
    tasks, replies = [], {}
    target = "codex" if source == "codex" else "claude"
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


def send(source, command, files, dry_run=False):
    if not command.strip() or any(not re.fullmatch(
            r"https://(?:drive|docs)\.google\.com/[^\s]+", f) for f in files):
        raise ValueError
    if dry_run:
        print(json.dumps(dict(source=source, files=len(files), dryRun=True)))
        return 0
    path, key = credentials()
    if key in command or any(key in f for f in files):
        raise ValueError
    now = datetime.now(timezone.utc)
    op = now.strftime("%Y-%m-%dT%H%M%SZ-") + secrets.token_hex(8)
    meta = dict(id=op, source=source, sentAt=now.isoformat())
    body = json.dumps(dict(**meta, command=command, files=files), ensure_ascii=False).encode()
    # Open before making the request. A logging error must never cause a retry.
    log = history()
    log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(log, "ab", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
        print("ID", op, flush=True)
        conn = http.client.HTTPSConnection(HOST, timeout=30)
        status = None
        try:
            conn.request("POST", path, body, {"Authorization": "Bearer " + key,
                         "Content-Type": "application/json; charset=utf-8"})
            status = conn.getresponse().status
            print("HTTP", status, flush=True)
        except (OSError, http.client.HTTPException):
            print("Delivery unknown. Check the chat and outbox before resending.", file=sys.stderr)
        finally:
            conn.close()
        try:
            stream.write((json.dumps(dict(**meta, http=status)) + "\n").encode())
            stream.flush()
        except OSError:
            print("History unavailable. Keep the ID. Do not retry automatically.", file=sys.stderr)
    return 0 if status and 200 <= status < 300 else 1


def main():
    parser = argparse.ArgumentParser()
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("doctor")
    outgoing = cmds.add_parser("send")
    outgoing.add_argument("--source", choices=CLIENTS, required=True)
    outgoing.add_argument("--dry-run", action="store_true")
    outgoing.add_argument("command", help="Use - to read from stdin")
    outgoing.add_argument("files", nargs="*")
    incoming = cmds.add_parser("inbox")
    incoming.add_argument("--source", choices=CLIENTS, required=True)
    incoming.add_argument("--id")
    listing = incoming.add_mutually_exclusive_group(required=True)
    listing.add_argument("--directory", type=Path)
    listing.add_argument("--stdin", action="store_true", help="One Drive filename per line")
    args = parser.parse_args()
    if args.action == "doctor":
        credentials()
        print("Configuration valid. Offline check only. History entries:", len(operations()))
    elif args.action == "send":
        command = sys.stdin.read() if args.command == "-" else args.command
        return send(args.source, command, args.files, args.dry_run)
    else:
        names = (p.name for p in args.directory.iterdir() if p.is_file()) if args.directory else (
            line.rstrip("\r\n") for line in sys.stdin)
        print(json.dumps(inbox(args.source, names, args.id), indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, TypeError):
        sys.exit("Check webhook configuration, input, Drive links and history permissions. "
                 "If an ID appeared, verify delivery before retrying.")
