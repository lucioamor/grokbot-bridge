# Grok Bot Bridge

**Ask Grok Bot a question in one agent and pick up the answer in another, without copying messages between chats.**

Works with **Codex**, **Claude Code**, **Grok Build** (formerly Cursor), **Antigravity**, **Devin CLI**, **Hermes Agent** and **OpenClaw**.

[Install by chat](#install-by-chat) · [How it works](#how-it-works) · [Manual setup](#setup) · [Conversation guide (EN / PT-BR)](docs/setup-pt-BR.md)

## Why this exists

You ask Grok Bot to review a launch plan while working in Claude Code. By the time the answer arrives, you’re in another project in Codex. You want the findings in front of you without tracking down the original chat, copying the answer or asking Grok Bot to do the work twice.

Grok Bot Bridge creates a two-way communication bus between your local coding agents and Grok Bot. Send requests from any supported client, and pick up Grok Bot's replies or handoffs in any of them, even in a different project.

## What you can do

| You want to | Ask your agent |
| --- | --- |
| Get a second opinion | “Ask Grok Bot to find the three riskiest assumptions in this plan.” |
| Follow up from another project | “What did Grok Bot say about the launch plan I sent from Claude Code?” |
| Find unfinished work | “Which requests are still open, and which need my input?” |
| Pick up a handoff | “Has Grok Bot left anything for OpenClaw? Summarize it before we start.” |

## Recommended workflow

1. **Claude Code** — “Send only the launch checklist to Grok Bot. Ask which steps lack a rollback plan.”
2. **Codex** — “Check Grok Bot’s reply to my checklist review. Which gaps could block the launch?”
3. **Codex** — “Draft the missing rollback steps here. Leave my files unchanged.”

The first prompt authorizes a live request and may use your quota. The second reads existing replies. You decide what happens next.

## Install by chat

Paste into any local coding agent. You need a [Grok Bot routine with a webhook trigger](https://docs.grok.com/grok-bot/routine-triggers) and private Drive access. Grok Build is optional.

```text
Install https://github.com/lucioamor/grokbot-bridge for my local clients.
Follow README.md and SECURITY.md. Verify the checkout or clone outside
this project. Preserve local changes. Check Drive access and credentials
privately. Never request or reveal secrets in chat, call the webhook, upload files
or change sharing. Run offline tests. Verify skills from another folder.
Report results and blockers.
```

In a **new session** outside the checkout, ask “Check my Grok Bot inbox without sending anything.” If [Drive access](#how-replies-work) fails, report the error. Only a complete listing can confirm an empty inbox.

## How it works

Solid arrows trace delivery. The dotted arrow shows an on-demand inbox check.

```mermaid
flowchart TB
  subgraph Clients["Local coding agents"]
    direction LR
    X[Codex]
    C[Claude Code]
    G[Grok Build]
    A[Antigravity]
    V[Devin CLI]
    E[Hermes]
    O[OpenClaw]
    X ~~~ C ~~~ G ~~~ A ~~~ V ~~~ E ~~~ O
  end
  Clients -->|Send| B[Grok Bot Bridge]
  B -->|Webhook| R[Grok Bot routine]
  R -->|Save reply| D[Google Drive outbox]
  R -->|Post reply| H[Grok Bot chat]
  Clients -.->|Check replies| D
  classDef client fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px
  class X,C,G,A,V,E,O client
```

Local clients share `~/.claude/grokbot/ops.jsonl` per user. Each entry records ID, source, UTC timestamp and HTTP status.

## Supported clients

All clients use [one skill](skills/grokbot/SKILL.md). A reply follows the request ID. A new task goes to its named recipient.

| Local client | Integration | Task prefix |
| --- | --- | --- |
| Codex | Plugin | `to-codex_` |
| Claude Code | Plugin | `to-claude_` |
| Grok Build (formerly Cursor) | Desktop and terminal skills | `to-grok-build_` |
| Antigravity | App and CLI skill | `to-antigravity_` |
| Devin CLI | Optional local skill | `to-devin_` |
| Hermes Agent | Profile skill | `to-hermes_` |
| OpenClaw | State or workspace skill | `to-openclaw_` |
| Other local agents | Custom skill directory | `to-<client>_` |

Earlier versions completed live handoffs with Codex and Claude Code. 0.5.0 tests cover offline routing for seven clients and a custom ID. Additional clients need local skill discovery, Python execution and Drive access. Devin Cloud is unsupported.

### What it does not do

- It never polls the inbox in the background. Ask when you want an update.
- It does not sync entire chats or project folders. Send only the context or files you choose.
- It never treats a reply or handoff as permission to act.

## Setup

1. Check Python 3.11+ (standard library only), installed clients, versions and marketplace paths. Resolve conflicts before installing.
2. Install only the requested plugins or skills. Keep the checkout in place for native marketplaces. Confirm profile scope before installing on shared machines.
3. Connect the bearer webhook and private Drive. Merge the [automation instructions](docs/automation-instruction.md). Without Drive, replies stay in chat.
4. Run [offline checks](#verify-without-sending). Confirm versions, activation and skill discovery in fresh sessions outside the checkout.

### Install from the repository root

Reuse a trusted checkout or clone into a permanent tools directory.

```sh
git clone https://github.com/lucioamor/grokbot-bridge.git
cd grokbot-bridge
```

Windows with both CLIs installed? Run `./scripts/install.ps1` in PowerShell 7. It registers the checkout and verifies both user plugins offline.

Both native plugins expose the same skill through marketplace discovery. Claude Code also keeps its slash commands. For individual installs, run the matching commands.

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

Select installed clients only. Use `python3` on Unix. The installer copies the skill, protocol and helper. It skips identical files and stops on unmanaged or modified skills.

```sh
python -I scripts/install_skills.py grok-build antigravity
# Optional, only if you use Devin CLI locally
python -I scripts/install_skills.py devin
# Optional, after checking profile visibility
python -I scripts/install_skills.py hermes openclaw
```

| Client | Global skill location |
| --- | --- |
| [Grok Build desktop](https://docs.grok.com/build/agents-window/help/customization/skills) and [terminal](https://docs.grok.com/build/features/skills-plugins-marketplaces) | `~/.cursor/skills/grokbot` and `~/.grok/skills/grokbot` |
| [Antigravity](https://antigravity.google/docs/skills/) | `~/.gemini/config/skills/grokbot` |
| [Devin CLI](https://docs.devin.ai/cli/extensibility/skills/overview) | `%APPDATA%/devin/skills/grokbot` on Windows or `$XDG_CONFIG_HOME/devin/skills/grokbot` (default `~/.config/devin/skills/grokbot`) on Unix |
| [Hermes Agent](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills/) | `$HERMES_HOME/skills/grokbot`, default `~/.hermes/skills/grokbot` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `$OPENCLAW_STATE_DIR/skills/grokbot`, default `~/.openclaw/skills/grokbot`. Shared by agents using that state. |

In a fresh session, prefer native `/grokbot` over imported plugins. Remote workers lack local credentials and Drive sync. Keep secrets private and cloud sync disabled during setup.

### Add a client

Choose a trusted absolute skill directory. The installer creates its `grokbot` child. For one OpenClaw agent, use its trusted workspace skills directory instead of shared state.

```sh
python -I scripts/install_skills.py --client my-agent --skills-dir "/absolute/path/to/skills"
python -I "/absolute/path/to/skills/grokbot/scripts/bridge.py" send --source auto --dry-run -- preview
```

Use 1–48 lowercase ASCII letters, digits and single separating hyphens. Start with a letter. Reserve `auto` for detection and `claude` for the legacy Claude Code inbox. Register `my-agent` and `to-my-agent` in the [routine](docs/automation-instruction.md) before live use.

**Which agent sent this?** An explicit `--source` wins. With `--source auto`, the installed helper reads its own manifest or recognizes its native plugin cache. Unknown or ambiguous installs stop. Installed apps, working directory and inherited session flags never choose the sender. For imported skills, pass the actual host ID explicitly.

### Local npx

**Local package only.** Version 0.5.0 has been tested with `npx` from a local archive. It has not been published to npm. For everyday setup, use [Install by chat](#install-by-chat).

To test the package from a trusted checkout, use Node.js 20+ and Python 3.11+ in PowerShell 7 or Bash. No npm dependencies or install hooks.

```sh
npm test
npm pack --ignore-scripts
npx --offline --yes --ignore-scripts "--package=$PWD/grokbot-bridge-0.5.0.tgz" grokbot-bridge --help
npx --offline --yes --ignore-scripts "--package=$PWD/grokbot-bridge-0.5.0.tgz" grokbot-bridge send --source codex --dry-run -- preview
```

Supports standalone `install`, `doctor`, `drive`, `inbox`, `new-id` and `send`. Use absolute paths. Never point native marketplaces at a disposable npx cache. For private messages use stdin with `-`. See [package checks](docs/package.md).

### Connect your Grok Bot routine and Drive

1. Create or reuse private `!Grok Bot` with direct children `uploads` and `outbox`.
2. Ask Grok Bot for a webhook routine. Grant read access to uploads and write access to outbox. Merge the [instruction block](docs/automation-instruction.md) into the routine and save. This step is manual.
3. Connect each client to the intended account or [configure local sync](#how-replies-work). List the outbox. Resolve ambiguous folders first. Attachments need a connector that returns private upload links.

### Credentials

Reuse existing credentials or open the routine’s Webhook section. Use the `api2.cursor.sh` URL and token without the Bearer prefix. Never use a [signed Grok Automation webhook](https://docs.grok.com/grok/automations/webhooks) secret or paste credentials into chat. For temporary access, launch the client from the same terminal.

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

Windows reads user variables only when both process variables are absent. Git Bash needs python3. WSL has a separate home and environment. With interop, use Windows Python and Windows paths to share credentials and locks. Otherwise set GROKBOT_HOME per runtime to an absolute directory. Avoid concurrent cross-OS writes.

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

Replies match by ID. Tasks match by recipient. The helper indexes filenames and history only. Read content through Drive or a synced folder.

```sh
python -I -X utf8 scripts/bridge.py inbox --source codex --directory "/path/to/!Grok Bot/outbox"
```

For automatic local lookup, create a private UTF-8 file named `drive.json` alongside `ops.jsonl` containing e.g. `{"root":"D:/My Drive/!Grok Bot"}`. Use the absolute path for your own account. Verify with `python -I -X utf8 scripts/bridge.py inbox --source codex --local`. Sync can lag behind the connector.

Try “List pending Grok requests” or “Any tasks for Codex?”

## Updating and recovering

Clean checkout only. Run `git pull --ff-only origin main`, reinstall selected clients and restart sessions. Resolve marketplace conflicts first. Allow plugin and outbox reads, private history writes and HTTPS to api2.cursor.sh for sends only.

Since 0.3.1, `new-id` and `send --id` reserve one ID per request. Reuse it across permission prompts. Latest history row wins. After a crash, check chat and outbox before authorizing another attempt. Legacy wrappers generate fresh IDs per call. See [protocol](docs/protocol.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| HTTP 401 | Verify the URL and matching token privately. |
| Timeout | Look for the ID in chat or Drive before considering another send. |
| No replies | Check Drive account, folder access, automation instructions and chat. |
| Conflict | Inspect duplicate sequence numbers or updates after a final. |
| Sandbox denies access | Check permissions for the history directory, network and Drive connection. |

## Project resources

[![Bridge tests](https://github.com/lucioamor/grokbot-bridge/actions/workflows/test.yml/badge.svg)](https://github.com/lucioamor/grokbot-bridge/actions/workflows/test.yml)

[Routine instructions](docs/automation-instruction.md) · [Agent protocol](docs/protocol.md) · [Security](SECURITY.md) · [Package checks](docs/package.md)

## Authorship and maintenance

This project was created by [Lucio Amorim](https://linkedin.com/in/lucioamorim).

When reusing, redistributing, or citing this work, keep the attribution credits and include a link to this repository.

## License

[Apache License 2.0](./LICENSE)
