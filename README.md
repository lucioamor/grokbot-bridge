# Grok Bot Bridge

Send a task to **Grok Bot** from your coding agent. Pick up the reply in another client, even in a different project.

| Local client | Integration | Task prefix |
| --- | --- | --- |
| Codex | Plugin | `to-codex_` |
| Claude Code | Plugin | `to-claude_` |
| Grok Build | Desktop and terminal skills | `to-grok-build_` |
| Antigravity | App and CLI skill | `to-antigravity_` |
| Devin CLI | Optional local skill | `to-devin_` |

Codex and Claude Code have been tested with a live routine. The additional skills have offline routing tests. Devin Cloud is outside the scope of the local installer.

[![Bridge tests](https://github.com/lucioamor/grokbot-bridge/actions/workflows/test.yml/badge.svg)](https://github.com/lucioamor/grokbot-bridge/actions/workflows/test.yml)

[Install by chat](#install-by-chat) · [Conversation guide (EN / PT-BR)](docs/setup-pt-BR.md) · [Manual setup](#setup) · [Automation instructions](docs/automation-instruction.md) · [Protocol](docs/protocol.md) · [Security](SECURITY.md) · [Apache 2.0](LICENSE)

> **Claude Code**  “Send the attached brief to Grok Bot and ask for open questions.”
>
> **Codex**  “Check what Grok replied to my last Claude request.”

The first request starts a run. The second reads Google Drive on demand. The bridge does not run a background listener. Reading an incoming task never authorizes execution.

## Install by chat

Paste this into your local coding agent from any project. You’ll need a [Grok Bot routine with a webhook trigger](https://docs.grok.com/grok-bot/routine-triggers) and private Google Drive access. Grok Build is an optional client. You can use the bridge without installing it.

```text
Set up https://github.com/lucioamor/grokbot-bridge for my user account.
Read the README and SECURITY.md. Find and verify an existing checkout or
clone into a dedicated permanent directory outside my current project.
Preserve local changes. Check Python, installed clients and existing marketplaces.
On Windows with Codex and Claude Code use PowerShell 7 and scripts/install.ps1.
For a single plugin follow its individual setup. Use scripts/install_skills.py
only for installed Grok Build, Antigravity and Devin CLI clients.
Check credentials privately. Never ask me to paste secrets into chat.
Check the intended Drive account and the private !Grok Bot folder.
Guide me through missing credentials, permissions and Grok Bot routine instructions.
Run offline tests and dry runs. Verify installed versions and skill discovery
outside the checkout. Report what works and what still needs my input.
Do not call the webhook, upload files or change sharing during setup.
```

Once installed, start a **new session** in another project and ask “Check my Grok Bot inbox without sending anything.” If the agent cannot read Drive, follow [How replies work](#how-replies-work). An empty inbox is a valid result only after a successful listing.

### Try a handoff

These are example messages. The first one authorizes a real run that may consume your automation quota.

1. **Claude Code** → “Ask Grok Bot for three risks of launching a public beta. Send only that question.”
2. **Codex** → “Has Grok answered my beta question from Claude Code? Summarize the reply and flag anything awaiting my decision.”
3. **Codex** → “Draft a launch checklist here using those findings. Leave my files unchanged.”

If several requests match, pick one by topic or time. The bridge shares operation metadata and Drive replies. It does not copy private chat transcripts or project files between clients.

## How it works

All clients are peers. Solid arrows show how a request travels. The dotted line shows where clients look for replies on demand.

```mermaid
flowchart TB
  subgraph Clients["Local coding agents"]
    direction LR
    X[Codex]
    C[Claude Code]
    G[Grok Build]
    A[Antigravity]
    V[Devin CLI]
    X ~~~ C ~~~ G ~~~ A ~~~ V
  end
  Clients -->|Send| B[Grok Bot Bridge]
  B -->|Webhook| R[Grok Bot routine]
  R -->|Save reply| D[Google Drive outbox]
  R -->|Post reply| H[Grok Bot chat]
  Clients -.->|Check replies| D
  classDef client fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px
  class X,C,G,A,V client
```

All clients on the same machine and user profile use `~/.claude/grokbot/ops.jsonl` to match operation IDs with replies. The history records the source, timestamp and HTTP status.

## Setup

Use Python 3.11+ with the standard library, a Grok Bot routine with a bearer-authenticated webhook, and a Google Drive connector or synced folder for receiving replies. Attachments require a connector that can upload and return private links. Give the bot access to the same private Drive folder. Configure the [automation instructions](docs/automation-instruction.md) once. Without a Drive copy, replies stay in the bot chat.

### Install from the repository root

For a fresh checkout, start in a directory where you keep long-lived tools. Skip cloning if you already have a trusted copy.

```sh
git clone https://github.com/lucioamor/grokbot-bridge.git
cd grokbot-bridge
```

On Windows with the Codex and Claude Code CLIs installed, run `./scripts/install.ps1` from PowerShell 7. It registers the local checkout for the current user, verifies both plugin versions and never calls the webhook. Keep the checkout in place. Open new sessions after installation.

Alternatively install either client individually from a trusted checkout.

**Codex**

```sh
codex plugin marketplace add .
codex plugin add grokbot-bridge@grokbot-bridge
```

**Claude Code**

```sh
claude plugin marketplace add .
claude plugin install grokbot-bridge@grokbot-bridge --scope user
```

### Install local skills

Choose only the clients you use. Run from the trusted checkout with Python 3.11+ (`python3` on Unix). The installer copies the skill, protocol and helper into the selected user directories. It skips identical files and refuses to overwrite unrecognized or modified skills.

```sh
python -I scripts/install_skills.py grok-build antigravity
# Optional, only if you use Devin CLI locally
python -I scripts/install_skills.py devin
```

| Client | Global skill location |
| --- | --- |
| [Grok Build desktop](https://docs.grok.com/build/agents-window/help/customization/skills) and [terminal](https://docs.grok.com/build/features/skills-plugins-marketplaces) | `~/.cursor/skills/grokbot` and `~/.grok/skills/grokbot` |
| [Antigravity](https://antigravity.google/docs/skills/) | `~/.gemini/config/skills/grokbot` |
| [Devin CLI](https://docs.devin.ai/cli/extensibility/skills/overview) | `%APPDATA%/devin/skills/grokbot` on Windows or `$XDG_CONFIG_HOME/devin/skills/grokbot` (default `~/.config/devin/skills/grokbot`) on Unix |

Start a fresh session and look for `/grokbot`. If the client also imports Claude plugins, prefer the native skill. Remote workers do not inherit your local credentials or synced Drive. Keep secrets private and do not enable cloud sync as part of setup.

### Connect your Grok Bot routine and Drive

1. In your private Drive, create or reuse `!Grok Bot` with two direct subfolders, `uploads` and `outbox`. Keep them private.
2. Ask Grok Bot for a routine with a webhook trigger, then open the routine’s Webhook section. Give it access to read uploads and write replies. Merge the [instruction block](docs/automation-instruction.md) into its existing rules and save it. The installer cannot configure your remote bot.
3. Connect the intended Drive account in each client or [configure local sync](#how-replies-work). Ask each client to list the outbox without opening unrelated files. Check the account before resolving duplicate folders.

### Credentials

Reuse existing values when upgrading. For new installations, get the URL and bearer token from the routine. This bridge accepts the bearer endpoint on `api2.cursor.sh` only. A [signed Grok Automation webhook](https://docs.grok.com/grok/automations/webhooks) uses a different protocol. Never substitute its signing secret. Supply only the token after Bearer. Never paste credentials into a chat. For a temporary session, start your client from the same terminal after setting the variables.

PowerShell 7

```powershell
$env:GROKBOT_WEBHOOK_URL = Read-Host 'Webhook URL' -MaskInput
$env:GROKBOT_WEBHOOK_KEY = Read-Host 'Webhook key' -MaskInput
```

Bash

```bash
read -rs -p 'Webhook URL: ' GROKBOT_WEBHOOK_URL
read -rs -p 'Webhook key: ' GROKBOT_WEBHOOK_KEY
export GROKBOT_WEBHOOK_URL GROKBOT_WEBHOOK_KEY
```

Windows user-level variables are also detected when both process variables are absent. Git Bash needs a working python3. Native WSL has a separate home and environment. To share Windows credentials and locking from WSL with interop enabled, use Windows Python directly with the Windows path to the installed script. Otherwise set GROKBOT_HOME to an absolute directory in each runtime and avoid concurrent writers across OS boundaries.

### Verify without sending

```sh
python -I -X utf8 scripts/bridge.py doctor
python -I -X utf8 scripts/bridge.py send --source codex --dry-run -- "preview"
python -I -X utf8 scripts/bridge.py send --source claude-code --dry-run -- "preview"
python -B -m unittest discover -s tests -v
```

Use python3 where appropriate. Doctor checks local configuration only. Dry runs require no credentials. Tests mock the network.

## How replies work

Ask any client “Has Grok replied yet?” Claude Code also provides the plugin commands `/grokbot-bridge:grok` and `/grokbot-bridge:grok-inbox`. The installed instructions resolve scripts relative to the plugin, independent of your project.

| Event | Where it appears |
| --- | --- |
| Accepted request | HTTP 2xx and an operation ID. Execution is still pending. |
| Reply | Grok Bot chat with [IDE] and, when configured, !Grok Bot/outbox |
| Update or question | `<id>_r01-progress.md` or `<id>_r02-question.md` |
| Completion | `<id>_r03-final.md` |
| New work | Task prefix from the table above followed by `<date>_<slug>.md` |

All clients read replies by ID. New tasks route by recipient. The assistant reads the Drive contents through the connector. The offline helper only indexes filenames and local history. With a synced outbox you can inspect it directly.

```sh
python -I -X utf8 scripts/bridge.py inbox --source codex --directory "/path/to/!Grok Bot/outbox"
```

For automatic local lookup, create a private UTF-8 file named `drive.json` alongside `ops.jsonl` containing e.g. `{"root":"D:/My Drive/!Grok Bot"}`. Use the absolute path for your own account. Verify with `python -I -X utf8 scripts/bridge.py inbox --source codex --local`. Sync can lag behind the connector.

Try “Has Grok replied to my last Claude Code request?”, “List all pending Grok requests” or “Does Grok have any tasks for Codex?” If several requests match, the agent may ask you to choose one because the log omits message text.

## Updating and recovering

From a clean checkout run `git pull --ff-only origin main`, then rerun the installer for your selected plugins or skills and start fresh sessions. Review any marketplace path conflict before continuing. Allow read access to the installed plugin and outbox, write access to the private history directory and HTTPS access to api2.cursor.sh for sends only.

Version 0.3.1 adds `new-id` and `send --id` for replay protection. Reuse one generated ID across permission prompts. The bridge reserves it before sending and appends an HTTP outcome when known. The latest row per ID wins. A crash may leave an unknown outcome. Check the outbox and chat before authorizing another attempt. The legacy wrappers generate a fresh ID on each call. See the [protocol](docs/protocol.md) for details.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| HTTP 401 | Verify the URL and matching token privately. |
| Timeout | Look for the ID in chat or Drive before considering another send. |
| No replies | Check Drive account, folder access, automation instructions and chat. |
| Conflict | Inspect duplicate sequence numbers or updates after a final. |
| Sandbox denies access | Check permissions for the history directory, network and Drive connection. |

## Authorship and maintenance

This project was created by [Lucio Amorim](https://linkedin.com/in/lucioamorim).

When reusing, redistributing, or citing this work, keep the attribution credits and include a link to this repository.

## License

[Apache License 2.0](./LICENSE)
