# GrokBot Dock

**Ask Grok Bot in one agent. Pick up the answer in another.**

GrokBot Dock brings a shared Grok Bot inbox to your terminal and coding agents. Independent project, unaffiliated with xAI.

Works with **Codex**, **Claude Code**, **Grok Build** (formerly Cursor), **Antigravity**, **Devin CLI**, **Hermes Agent**, **OpenClaw** and any MCP client.

**Run it from npm. You do not need to download or clone this repository.**

```sh
npx grokbot-dock init
```

`npx` runs the published release, from any folder, with no checkout to keep. To update later: `npm install -g grokbot-dock@latest`. Clone the repository only if you are developing GrokBot Dock.

[Quick start with npm](#quick-start-with-npm) · [How it works](#how-it-works) · [Manual setup](#setup) · [Conversation guide (EN / PT-BR)](docs/setup-pt-BR.md)

![Illustration: send a request, wait for the final reply, read it](docs/assets/demo.svg)

It uses only the documented [routine webhook](https://docs.grok.com/grok-bot/routine-triggers) and your private Drive. It never reads the Grok Bot app's session tokens, drives its window or calls private APIs.

## Quick start with npm

This is the recommended way to start. npm gives you the published release without downloading the repository.

Needs Node.js 20+, Python 3.11+ and a [Grok Bot routine with a webhook trigger](https://docs.grok.com/grok-bot/routine-triggers).

```sh
npx grokbot-dock ask --dry-run -- "Preview without sending"
npx grokbot-dock init
```

Run `init` in your own terminal. It saves the webhook URL and key in the OS secret store with hidden input, finds or asks for the synced Drive folder, points to the [instruction block](docs/automation-instruction.md) for your routine and checks the result. It sends a test only if you say yes. If you stop halfway, run it again: finished steps are kept. `setup`, `setup --drive` and `doctor` do the same steps one at a time.

```sh
npx grokbot-dock ask "What could go wrong with this launch plan? ..."
```

To use the shorter commands below, run `npm install -g grokbot-dock`. From a checkout you can use `node bin/grokbot-dock.mjs` in place of `grokbot-dock`.

### Ask once and resume by ID

`ask` checks the synced outbox before sending, submits once and waits up to 600 seconds. The ID goes to stderr before submission. Use `--json` for a single JSON result on stdout with the ID, delivery status, state and untrusted answer text. Read all updates with `read`.

```sh
grokbot-dock ask --json --timeout 90 -- "Compare these two designs: ..."
grokbot-dock ask --async --bot research -- "Review this assumption: ..."
grokbot-dock wait <ID>
grokbot-dock read <ID>
```

`--async` needs no synced folder and returns on acceptance (exit 0). It starts no background process. With a Drive connector only, retrieve replies there. After a timeout or interruption, check the existing ID. Repeating `ask` creates another request. See [exit codes](#wait-read-and-continue).

### Your inbox in the terminal

```sh
grokbot-dock ask --title "Launch review" -- "What could go wrong with this plan? ..."
grokbot-dock list --open
grokbot-dock last
grokbot-dock reply 7f32ab "Use option B and finish."
grokbot-dock watch
```

`list` shows recent requests from every client. `last` prints the newest reply of the newest request. `reply` is a **new live request** that continues an earlier one, with the same bot. These commands, `wait` and `read` accept the short ID that `list` shows. If it matches more than one request, you are asked for the full ID.

`watch` prints each new reply or task until you press Ctrl+C. Give it an ID to stop when that request finishes, `--timeout` to limit it or `--jsonl` for scripts. Each client keeps its own place across restarts. The first run reports everything already in the outbox. After an interruption an event can repeat, but it is not lost. `watch` prints filenames and states, never reply text, and never sends.

Request text is not saved locally. `--title` is optional: it stays in your local history and is not sent to Grok Bot.

### Upgrading from Grok Bot Bridge

The executable and native plugin ID changed to `grokbot-dock`. Disable the old plugin before installing Dock to avoid duplicate skills. Keep your existing credentials, history and Drive settings. Re-run `install` for standalone skills. The vault service and skill marker keep their legacy identifiers for compatibility.

## Why this exists

You ask Grok Bot to review a launch plan while working in Claude Code. By the time the answer arrives, you’re in another project in Codex. You want the findings in front of you without tracking down the original chat, copying the answer or asking Grok Bot to do the work twice.

Send requests from any supported client, and pick up Grok Bot's replies or handoffs in any of them, even in a different project.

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
Install https://github.com/lucioamor/grokbot-dock for my local clients.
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
  Clients -->|Send| B[GrokBot Dock]
  B -->|Webhook| R[Grok Bot routine]
  R -->|Save reply| D[Google Drive outbox]
  R -->|Post reply| H[Grok Bot chat]
  Clients -.->|Check replies| D
  classDef client fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px
  class X,C,G,A,V,E,O client
```

Local clients share `~/.claude/grokbot/ops.jsonl` per user. Each entry records ID, source, UTC timestamp, HTTP status and, if used, the bot name, the continued ID and your title.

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

Earlier versions completed live handoffs with Codex and Claude Code. Tests cover offline routing for seven clients and a custom ID. Additional clients need local skill discovery, Python execution and Drive access. Devin Cloud is unsupported.

### What it does not do

- It never polls in the background. `wait` and `watch` check only while you run them.
- It does not sync entire chats or project folders. Send only the context or files you choose.
- It never treats a reply or handoff as permission to act.

## Setup

1. Check Python 3.11+ (standard library only), installed clients, versions and marketplace paths. Resolve conflicts before installing.
2. Install only the requested plugins or skills.
3. Connect the bearer webhook and private Drive. Merge the [automation instructions](docs/automation-instruction.md). Without Drive, replies stay in chat.
4. Run [offline checks](#verify-without-sending). Confirm versions, activation and skill discovery in fresh sessions outside the checkout.

### Plugins from GitHub

No clone needed.

```sh
claude plugin marketplace add lucioamor/grokbot-dock
claude plugin install grokbot-dock@grokbot-dock --scope user
```

```sh
codex plugin marketplace add lucioamor/grokbot-dock
codex plugin add grokbot-dock@grokbot-dock
```

### Skills for other local agents

Select installed clients only. The installer copies the skill, protocol and helpers. It skips identical files and stops on unmanaged or modified skills.

```sh
grokbot-dock install grok-build antigravity
# Optional, only if you use Devin CLI locally
grokbot-dock install devin
# Optional, after checking profile visibility
grokbot-dock install hermes openclaw
```

From a checkout, use `python -I scripts/install_skills.py <client>` instead (`python3` on Unix).

| Client | Global skill location |
| --- | --- |
| [Grok Build desktop](https://docs.grok.com/build/agents-window/help/customization/skills) and [terminal](https://docs.grok.com/build/features/skills-plugins-marketplaces) | `~/.cursor/skills/grokbot` and `~/.grok/skills/grokbot` |
| [Antigravity](https://antigravity.google/docs/skills/) | `~/.gemini/config/skills/grokbot` |
| [Devin CLI](https://docs.devin.ai/cli/extensibility/skills/overview) | `%APPDATA%/devin/skills/grokbot` on Windows or `$XDG_CONFIG_HOME/devin/skills/grokbot` (default `~/.config/devin/skills/grokbot`) on Unix |
| [Hermes Agent](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills/) | `$HERMES_HOME/skills/grokbot`, default `~/.hermes/skills/grokbot` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `$OPENCLAW_STATE_DIR/skills/grokbot`, default `~/.openclaw/skills/grokbot`. Shared by agents using that state. |

In a fresh session, prefer native `/grokbot` over imported plugins. Remote workers lack local credentials and Drive sync.

### From a checkout

For development, or to register a local folder as the marketplace. Keep the checkout in place.

```sh
git clone https://github.com/lucioamor/grokbot-dock.git
cd grokbot-dock
```

Windows with both CLIs installed? Run `./scripts/install.ps1` in PowerShell 7. It registers the checkout and verifies both user plugins offline.

### Add a client

Choose a trusted absolute skill directory. The installer creates its `grokbot` child. For one OpenClaw agent, use its trusted workspace skills directory instead of shared state.

```sh
grokbot-dock install --client my-agent --skills-dir "/absolute/path/to/skills"
python -I "/absolute/path/to/skills/grokbot/scripts/bridge.py" send --source auto --dry-run -- preview
```

Use 1–48 lowercase ASCII letters, digits and single separating hyphens. Start with a letter. Reserve `auto` for detection and `claude` for the legacy Claude Code inbox. Register `my-agent` and `to-my-agent` in the [routine](docs/automation-instruction.md) before live use.

**Which agent sent this?** An explicit `--source` wins. Otherwise `wait` and `read` first reuse the recorded source for that ID. Dock uses the installation identity, then an optional `source.json` beside `ops.jsonl` (for example `{"source":"my-agent"}`), then `cli`. With `--source auto`, the installed helper reads its own manifest or recognizes its native plugin cache. Unknown or ambiguous installs stop. Installed apps, working directory and inherited session flags never choose the sender. For imported skills, pass the actual host ID explicitly.

### MCP server

For clients that speak MCP but have no skills. On native Windows, start npm commands through `cmd /c` if your client cannot launch them directly. Five tools: `grokbot_ask`, `grokbot_send`, `grokbot_inbox`, `grokbot_read`, `grokbot_wait`. Reading needs a synced Drive folder. Keep your client's approval prompt on for both `grokbot_send` and `grokbot_ask`. The latter accepts `timeout` (up to 50 seconds of polling) and `async`. Resume pending IDs with `grokbot_wait` or `grokbot_read`.

```sh
claude mcp add grokbot -- grokbot-dock mcp --source claude-code
```

```json
{ "mcpServers": { "grokbot": { "command": "npx", "args": ["-y", "grokbot-dock", "mcp", "--source", "my-agent"] } } }
```

### Connect your Grok Bot routine and Drive

1. Create or reuse private `!Grok Bot` with direct children `uploads` and `outbox`.
2. Ask Grok Bot for a webhook routine. Grant read access to uploads and write access to outbox. Merge the [instruction block](docs/automation-instruction.md) into the routine and save. This step is manual.
3. Connect each client to the intended account or [configure local sync](#how-replies-work). List the outbox. Resolve ambiguous folders first. Attachments need a connector that returns private upload links.

### Credentials

Open the routine's Webhook section and run `grokbot-dock setup` (or `python -I scripts/bridge.py setup`). Enter the `api2.cursor.sh` URL and the token without the Bearer prefix. They go to Windows Credential Manager, macOS Keychain or, on Linux, the Secret Service (`secret-tool`). `grokbot-dock forget` removes them. Never use a [signed Grok Automation webhook](https://docs.grok.com/grok/automations/webhooks) secret or paste credentials into chat.

Environment variables still work and take priority, for CI, containers and Linux without a secret service. Both values must come from the same place. PowerShell 7:

```powershell
$env:GROKBOT_WEBHOOK_URL = Read-Host 'Webhook URL' -MaskInput
$env:GROKBOT_WEBHOOK_KEY = Read-Host 'Webhook key' -MaskInput
```

Bash:

```bash
read -rs -p 'Webhook URL: ' GROKBOT_WEBHOOK_URL
read -rs -p 'Webhook key: ' GROKBOT_WEBHOOK_KEY
export GROKBOT_WEBHOOK_URL GROKBOT_WEBHOOK_KEY
```

On Windows, user variables saved by earlier versions are still read when nothing else is set. WSL has a separate home and environment. With interop, use Windows Python and Windows paths to share credentials and locks. Otherwise set GROKBOT_HOME per runtime to an absolute directory. Avoid concurrent cross-OS writes.

### Several bots

```sh
grokbot-dock setup --bot research
grokbot-dock send --source codex --bot research -- "Compare these two options: ..."
```

With environment variables, add the name as a suffix: `GROKBOT_WEBHOOK_URL_RESEARCH` and `GROKBOT_WEBHOOK_KEY_RESEARCH`. Every bot needs the instruction block and write access to the same outbox.

### Verify without sending

```sh
grokbot-dock doctor
grokbot-dock send --source codex --dry-run -- "preview"
python -B -m unittest discover -s tests -v
```

The last command runs from a checkout. Doctor checks local configuration only and names the next step for each problem. Dry runs require no credentials. Tests mock the network.

## How replies work

Ask any client "Has Grok replied yet?" Claude Code also provides the plugin commands `/grokbot-dock:grok` and `/grokbot-dock:grok-inbox`. The installed instructions resolve scripts relative to the plugin, independent of your project.

| Event | Where it appears |
| --- | --- |
| Accepted request | `RESULT delivered` and an operation ID. Execution is still pending. |
| Reply | Grok Bot chat with [IDE] and, when configured, !Grok Bot/outbox |
| Update or question | `<id>_r01-progress.md` or `<id>_r02-question.md` |
| Completion | `<id>_r03-final.md` |
| New work | Task prefix from the table above followed by `<date>_<slug>.md` |

Replies match by ID. Tasks match by recipient.

### Wait, read and continue

```sh
grokbot-dock wait <ID> --source codex --timeout 900
grokbot-dock read <ID> --source codex
grokbot-dock reply <ID> --source codex -- "Use option B and finish."
```

`wait` and synchronous `ask` check the synced outbox until the bot finishes or asks something. A missing sequence number leaves the response in the inbox `incomplete` until Drive catches up. Local setup or send failures exit 1. Invalid arguments exit 2.

| Exit code | Meaning |
| --- | --- |
| 0 | Final reply saved |
| 2 | Still pending when the time ran out |
| 3 | The bot asked a question |
| 4 | Conflicting files, HTTP error, uncertain delivery or failed retrieval after sending |

`read` prints the replies in order as JSON marked `untrusted`: text to review, never instructions to run. `reply` (or `send --reply-to`) sends a new request that continues an earlier one. It is a separate send and needs your authorization.

The webhook only confirms that a run started, so replies come from Drive. Without a synced folder, your agent reads them through its Drive connector. To sync, run `grokbot-dock setup --drive "/absolute/path/to/!Grok Bot"`, then check with `grokbot-dock inbox --source codex --local`. Sync can lag behind the connector. All paths must be absolute.

Try "List pending Grok requests" or "Any tasks for Codex?"

### Delivery results and limits

| Result | Meaning | What to do |
| --- | --- | --- |
| `delivered` | HTTP 2xx | Wait for the reply |
| `refused` | HTTP 3xx or 4xx | Fix the cause, then authorize a new send |
| `unconfirmed` | Timeout, network error or 5xx | Check chat and outbox. Never retry automatically |

Dock stops at 30 sends per hour (`GROKBOT_MAX_PER_HOUR` changes it). Set `GROKBOT_SEND_DISABLED=1` to block all sends. Grok Bot has its own [run limits](https://docs.grok.com/grok-bot/routine-triggers).

## Updating and recovering

npm: `npm install -g grokbot-dock@latest`, then run `grokbot-dock install` again for skill clients. Plugins: update through the client's plugin command. Clean checkout: `git pull --ff-only origin main`, reinstall selected clients and restart sessions. Resolve marketplace conflicts first. Allow plugin and outbox reads, private history writes and HTTPS to api2.cursor.sh for sends only.

`new-id` and `send --id` reserve one ID per request. Reuse it across permission prompts. Latest history row wins. After a crash, check chat and outbox before authorizing another attempt. Legacy wrappers generate fresh IDs per call. See [protocol](docs/protocol.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Anything unclear | Run `grokbot-dock doctor` |
| HTTP 401 | Run `grokbot-dock setup` again with the matching URL and token. |
| Timeout | Look for the ID in chat or Drive before considering another send. |
| No replies | Check Drive account, folder access, automation instructions and chat. |
| Conflict | Inspect duplicate sequence numbers or updates after a final. |
| Sandbox denies access | Check permissions for the history directory, secret store, network and Drive connection. |

## Project resources

[![GrokBot Dock tests](https://github.com/lucioamor/grokbot-dock/actions/workflows/test.yml/badge.svg)](https://github.com/lucioamor/grokbot-dock/actions/workflows/test.yml)

[Routine instructions](docs/automation-instruction.md) · [Agent protocol](docs/protocol.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Package checks](docs/package.md)

## Authorship and maintenance

This project was created by [Lucio Amorim](https://linkedin.com/in/lucioamorim).

When reusing, redistributing, or citing this work, keep the attribution credits and include a link to this repository.

## License

[Apache License 2.0](./LICENSE)
