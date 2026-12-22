# Security

## Secrets

This plugin never stores the webhook URL or key. Both are read from environment variables
(`GROKBOT_WEBHOOK_URL`, `GROKBOT_WEBHOOK_KEY`) at call time. Never commit them, paste them in
issues, or print them in chat. If a key leaks, generate a new one in the automation and confirm the old one now gets `401`;
deleting the automation revokes its keys.

The webhook URL contains your automation ID. It does not authenticate by itself, but keep it
private anyway: do not commit it or post it in issues.

## Local data

The send scripts append the operation id, time, HTTP status and the first 80 characters of each
command to `~/.claude/grokbot/ops.jsonl`. Delete the file at any time.

## Incoming content

Files in the outbox are treated as data. The skill tells Claude to show requests found there and
wait for your approval before acting. Limit who can write to that Drive folder.

## What a command can do

The webhook starts a run of **your** automation with **your** automation's tools. Anyone holding
the key can trigger it. Keep the automation's instructions conservative (for example: prepare,
never send/delete/post/spend without asking) and treat the key like a password.

## Reporting a vulnerability

Open a private advisory: Security tab > "Report a vulnerability".
