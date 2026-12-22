# grokbot-bridge

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-black.svg)](./LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757.svg)](https://docs.claude.com/en/docs/claude-code/plugins)
[![Cursor Automations](https://img.shields.io/badge/Cursor-Automations-000000.svg)](https://cursor.com/docs/cloud-agent/automations)

Talk to a **Cursor Automation** from **Claude Code**. One slash command fires the automation's
webhook; the reply comes back through a channel you control (Google Drive outbox or Slack).

```
Claude Code ──/grok "..."──▶ POST webhook ──▶ Cursor Automation (cloud agent)
     ▲                                              │
     └──── reads reply ◀── Drive outbox / Slack ◀───┘
```

## Why not just MCP?

Cursor Automations expose a webhook **trigger**, not an MCP server. The webhook is
fire-and-forget: the POST starts a run, and the docs do not describe a reply to the caller.
This plugin wraps that trigger and standardizes the return path so the loop closes.

| Option | Direction | Notes |
|---|---|---|
| **Webhook + return channel (this plugin)** | two-way | Targets your existing automation |
| Cloud Agents API (`/v1/agents`) | two-way | Launches its own agents, not the automation |
| Automation "Send to Slack" | out only | Used here as an optional return channel |

## Requirements

- Claude Code with plugin support.
- A [Cursor Automation](https://cursor.com/automations) with a **webhook** trigger.
- Send: PowerShell 7+ (`pwsh`), or bash with `curl` and `python3`.
- Receive: a Google Drive connector in Claude Code, and Drive access for the automation.

## Setup

### 1. Get the webhook URL and key

1. Open the automation, add a **Webhook** trigger and save it.
2. Copy the webhook URL (`https://api2.cursor.sh/automations/webhook/<automation-id>`).
3. Click **Generate auth header** to create the webhook API key. The key is the value after
   `Bearer`.

The `<automation-id>` in the URL is **not** the key. A request without the right key gets `401`.

### 2. Set environment variables

Never commit these, and never paste the key into a chat.

```powershell
# Windows (PowerShell 7+)
[Environment]::SetEnvironmentVariable('GROKBOT_WEBHOOK_URL','https://api2.cursor.sh/automations/webhook/<automation-id>','User')
[Environment]::SetEnvironmentVariable('GROKBOT_WEBHOOK_KEY',(Read-Host 'Webhook key' -MaskInput),'User')
```

```sh
# macOS / Linux: add to your shell profile (keep that file private)
export GROKBOT_WEBHOOK_URL='https://api2.cursor.sh/automations/webhook/<automation-id>'
read -rs GROKBOT_WEBHOOK_KEY && export GROKBOT_WEBHOOK_KEY
```

Restart Claude Code (or the desktop app) so it sees the new variables.

### 3. Install the plugin

```
/plugin marketplace add lucioamor/grokbot-bridge
/plugin install grokbot-bridge@grokbot-bridge
```

Start a new session afterwards.

### 4. Teach the automation to reply

Paste [docs/automation-instruction.md](./docs/automation-instruction.md) into the automation.
Without it, replies only show up in the automation chat and `/grok-inbox` finds nothing.

### 5. Test

```
/grok reply "ok"
```

Expect `HTTP 200`. Wait for the run to finish, then:

```
/grok-inbox
```

## Use

```
/grok summarize 2026-10-20_minutes.docx and list open decisions
/grok-inbox
```

Or ask in plain language ("send this to Grok Bot"): the `grokbot` skill triggers. Claude sends
only when you ask. Nothing is polled in the background.

Payload sent:

```json
{ "id": "2026-10-21T143005Z-a3f9", "command": "...", "files": ["..."], "source": "claude-code", "sentAt": "2026-10-21T14:30:05Z" }
```

Replies land in the Drive folder `!Grok Bot/outbox` as `<id>_r01-progress.md`,
`<id>_r02-question.md`, ... and the operation is closed when `<id>_rNN-final.md` exists. Work the
automation sends to you arrives as `to-claude_<date>_<slug>.md`. The folder names are set in
`skills/grokbot/SKILL.md` and `docs/automation-instruction.md`; change both to use others.

## Troubleshooting

| Symptom | Cause |
|---|---|
| `Set GROKBOT_WEBHOOK_URL and ...` | Variables not visible; restart the app |
| `HTTP 401` | Wrong or missing key (the automation ID is not the key) |
| `HTTP 400` | Key cannot start this automation |
| `HTTP 403` | Team IP allow-list blocks your address |
| `/grok-inbox` finds nothing | Run not finished, instruction not pasted, or no Drive access |

## What's inside

```
.claude-plugin/   plugin.json, marketplace.json
commands/         /grok (send), /grok-inbox (receive)
skills/grokbot/   skill: send + receive protocol
scripts/          send.ps1 (pwsh 7+), send.sh (bash + curl + python3)
```

## Security

Secrets live only in env vars. See [SECURITY.md](./SECURITY.md). Anyone with the key can run your
automation, so keep its instructions conservative.

## Roadmap

- [ ] Automatic notification of new replies
- [ ] Signed payloads once Cursor documents webhook verification for automations
- [ ] Optional Cloud Agents API mode for streaming results

## Authorship and maintenance

This project was created by [Lucio Amorim](https://linkedin.com/in/lucioamorim).

When reusing, redistributing, or citing this work, keep the attribution credits and include a link to this repository.

## License

[Apache License 2.0](./LICENSE)
