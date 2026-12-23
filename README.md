# Grok Bot Bridge

Delegate work to a Cursor Automation from **Claude Code** or **Codex**. Pick up the answer in either client, even in a different project.

[Setup](#setup) · [How replies work](#how-replies-work) · [Protocol](docs/protocol.md) · [Security](SECURITY.md) · [Apache 2.0](LICENSE)

> **Claude Code**  “Send the attached brief to Grok Bot and ask for open questions.”
>
> **Codex**  “Check what Grok replied to my last Claude request.”

The first request starts a run. The second reads Google Drive on demand. Neither client runs a background listener. Reading an incoming task never authorizes execution.

```mermaid
flowchart TD
  C[Claude Code] -->|Explicit request| B[Bridge]
  X[Codex] -->|Explicit request| B
  B -->|HTTPS POST| A[Cursor Automation]
  B -->|ID and status| L[Shared local history]
  A --> H[Grok Bot chat]
  A --> D[Google Drive outbox]
  D -->|Read on request| C
  D -->|Read on request| X
```

## Setup

Use Python 3.11+ with the standard library, a webhook-enabled [Cursor Automation](https://cursor.com/automations), and a Google Drive connector in each client that will read replies. Give the automation access to the same private Drive folder. Configure the [automation instructions](docs/automation-instruction.md) once. Without a Drive copy, replies stay in the bot chat.

### Install from the repository root

On Windows with both CLIs installed, run `./scripts/install.ps1` from PowerShell 7. It registers the local checkout for the current user, verifies both plugin versions and never calls the webhook. Keep the checkout in place. Open new sessions after installation.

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

### Credentials

Reuse existing values when upgrading. For new installations, get the URL and bearer token from your automation. Supply only the token after Bearer. Never paste credentials into a chat. For a temporary session, start your client from the same terminal after setting the variables.

PowerShell 7

```powershell
$env:GROKBOT_WEBHOOK_URL = Read-Host 'Webhook URL'
$env:GROKBOT_WEBHOOK_KEY = Read-Host 'Webhook key' -MaskInput
```

Bash

```bash
read -r -p 'Webhook URL: ' GROKBOT_WEBHOOK_URL
read -rs -p 'Webhook key: ' GROKBOT_WEBHOOK_KEY
export GROKBOT_WEBHOOK_URL GROKBOT_WEBHOOK_KEY
```

Windows user-level variables are also detected when both process variables are absent. For WSL, configure its own environment. For shared history across runtimes set GROKBOT_HOME to the absolute path of the same directory in each runtime.

### Verify without sending

```sh
python -I -X utf8 scripts/bridge.py doctor
python -I -X utf8 scripts/bridge.py send --source codex --dry-run -- "preview"
python -B -m unittest discover -s tests -v
```

Use python3 where appropriate. Doctor checks local configuration only. Dry runs require no credentials. Tests mock the network.

## How replies work

Ask in English or Portuguese in either client, e.g. “O que o Grok respondeu?” Claude Code also provides the plugin commands `/grokbot-bridge:grok` and `/grokbot-bridge:grok-inbox`. The installed instructions resolve scripts relative to the plugin, independent of your project.

| Event | Where it appears |
| --- | --- |
| Accepted request | HTTP 2xx and an operation ID. Execution is still pending. |
| Reply | Grok Bot chat with [IDE] and, when configured, !Grok Bot/outbox |
| Update or question | `<id>_r01-progress.md` or `<id>_r02-question.md` |
| Completion | `<id>_r03-final.md` |
| New work | `to-codex_<date>_<slug>.md` or `to-claude_<date>_<slug>.md` |

Both clients read replies by ID. New tasks route by recipient. The assistant reads the Drive contents through the connector. The offline helper only indexes filenames and local history. With a synced outbox you can inspect it directly.

```sh
python -I -X utf8 scripts/bridge.py inbox --source codex --directory "/path/to/!Grok Bot/outbox"
```

## Upgrading from 0.2

- Both wrappers now use Python. Existing invocations default to claude-code. Pass `-Source codex` in PowerShell or `--source codex` before the command in Bash. Use links from drive.google.com or docs.google.com for attachments in !Grok Bot/uploads.
- The payload keeps id, command, files, source and sentAt. New IDs have a longer random suffix. Existing four-digit suffixes still match.
- Both clients use `~/.claude/grokbot/ops.jsonl`. Older summaries are ignored. New records omit command text. No migration required.
- Update the automation instructions to support incoming Codex tasks. Existing ID-based replies remain readable.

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
