# Contributing

## Ground rules
- Python standard library only. No npm dependencies or install hooks.
- Only documented Grok Bot interfaces. No app tokens, private APIs or UI automation.
- Sends happen on explicit request, one attempt, no automatic retry.
- Never print or log credentials, request text or reply text in diagnostics. History stores metadata and the optional title only.

## Checks
```sh
python -B -m unittest discover -s tests -v
npm test
```

Keep the version equal in `package.json`, both plugin manifests and `scripts/mcp_server.py`, and add a line to `CHANGELOG.md`.

## Live end-to-end check
Tests mock the network. Before a release, with your own routine and outbox:

1. `grokbot-dock doctor`
2. `grokbot-dock send --source codex -- "Reply PONG in chat and save it as the final reply."`
3. `grokbot-dock wait <ID> --source claude-code`
4. `grokbot-dock read <ID> --source claude-code`

Record the date, version and result in the pull request, without IDs or private content.

## Reporting problems
Use the issue templates. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
