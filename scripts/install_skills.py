"""Install only the selected local clients. No network, credentials or project edits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

# -I excludes the script directory. Import only from this trusted installation.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bridge import valid_source

ROOT = Path(__file__).resolve().parents[1]


def locations(home, windows, env):
    devin = Path(env.get("APPDATA") or home / "AppData/Roaming") if windows else (
        Path(env.get("XDG_CONFIG_HOME") or home / ".config"))
    claw_home = Path(env.get("OPENCLAW_HOME") or home)
    return {
        "grok-build": [home / ".cursor/skills", home / ".grok/skills"],
        "antigravity": [home / ".gemini/config/skills"],
        "devin": [devin / "devin/skills"],
        "hermes": [Path(env.get("HERMES_HOME") or home / ".hermes") / "skills"],
        "openclaw": [Path(env.get("OPENCLAW_STATE_DIR") or claw_home / ".openclaw") / "skills"],
    }


def bundle():
    return {"SKILL.md": (ROOT / "skills/grokbot/SKILL.md").read_bytes(),
            "protocol.md": (ROOT / "docs/protocol.md").read_bytes(),
            "scripts/bridge.py": (ROOT / "scripts/bridge.py").read_bytes(),
            "scripts/vault.py": (ROOT / "scripts/vault.py").read_bytes(),
            "scripts/mcp_server.py": (ROOT / "scripts/mcp_server.py").read_bytes()}


def install(folder, source):
    if not valid_source(source):
        raise ValueError("Invalid client identifier")
    files = bundle()
    manifest = folder / ".grokbot-bridge.json"
    if not folder.is_absolute() or folder.is_symlink():
        raise ValueError(f"Unsafe destination: {folder}")
    if folder.exists():
        if not manifest.is_file() or manifest.is_symlink():
            raise ValueError(f"Unmanaged skill at {folder}")
        previous = json.loads(manifest.read_text("utf-8"))
        if previous.get("source", source) != source:
            raise ValueError(f"Different client already installed at {folder}")
        for name in files:
            path = folder / name
            # A file that a newer release adds is fine while nothing occupies its place.
            if name not in previous and not path.exists() and not path.is_symlink():
                continue
            if (path.is_symlink() or path.parent.is_symlink() or not path.is_file()
                    or previous.get(name) != hashlib.sha256(path.read_bytes()).hexdigest()):
                raise ValueError(f"Preserving modified skill at {folder}")
    else:
        folder.mkdir(parents=True)
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    hashes["source"] = source
    hashes["version"] = json.loads((ROOT / "package.json").read_text("utf-8"))["version"]
    files[manifest.name] = json.dumps(hashes, sort_keys=True).encode()
    for name, data in files.items():
        path = folder / name
        if path.is_file() and path.read_bytes() == data:
            continue
        path.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp.write(data)
        os.replace(temp.name, path)
    print(f"{source}: {folder}")


if __name__ == "__main__":
    clients = locations(Path.home(), os.name == "nt", os.environ)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clients", nargs="*", help=", ".join(clients))
    parser.add_argument("--client", help="Custom client slug, e.g. my-agent")
    parser.add_argument("--skills-dir", type=Path, help="Absolute user skills directory")
    args = parser.parse_args()
    if args.client is not None or args.skills_dir is not None:
        if args.clients or not valid_source(args.client) or not args.skills_dir or not args.skills_dir.is_absolute():
            parser.error("Use --client SLUG with --skills-dir ABSOLUTE_DIRECTORY only")
        clients = {args.client: [args.skills_dir]}
        args.clients = [args.client]
    elif not args.clients or any(name not in clients for name in args.clients):
        parser.error("Select clients from: " + ", ".join(clients))
    try:
        for client in dict.fromkeys(args.clients):
            for base in clients[client]:
                install(base / "grokbot", client)
    except (OSError, ValueError, AttributeError) as exc:
        parser.exit(1, f"Installation stopped: {exc}\n")
