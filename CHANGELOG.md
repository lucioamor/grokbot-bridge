# Changelog

## 0.6.0

### Added
- `wait` with exit codes for final, pending, question and attention.
- `read` returns reply bodies in order, marked untrusted.
- `send --reply-to ID` to continue a request, and `--bot NAME` for several bots.
- `setup` and `forget`: webhook credentials in the OS secret store.
- `doctor` checks credentials, history and Drive, with the next step for each.
- Explicit send results: `delivered`, `refused`, `unconfirmed`.
- Hourly send limit (`GROKBOT_MAX_PER_HOUR`) and `GROKBOT_SEND_DISABLED`.
- Stdio MCP server (`grokbot-bridge mcp`).
- npm distribution, `CONTRIBUTING.md` and issue templates.

### Changed
- Update the routine with the new [instruction block](docs/automation-instruction.md) to handle `replyTo`.
- The npm CLI finds Python 3.11+ through `python`, `py -3` or `python3`.

### Fixed
- Skill installs from 0.5.0 upgrade when a release adds files.

## 0.5.0

- One portable skill shared across clients and an offline npx launcher.

## 0.1.0

- First release.
