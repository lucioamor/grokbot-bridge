# Changelog

## 0.7.0

- Published on npm as [`grokbot-dock`](https://www.npmjs.com/package/grokbot-dock). Start with `npx grokbot-dock init`. npm runs the published release, so you do not need to download or clone the repository. Update with `npm install -g grokbot-dock@latest`.
- Renamed the CLI, npm package and native plugins to GrokBot Dock (`grokbot-dock`). Existing vault keys, history, Drive settings and managed skills remain compatible.
- Added `ask` and MCP `grokbot_ask` for one submission with bounded waiting, reply text and a resumable ID. CLI options include `--async`, `--json`, `--timeout`, `--bot` and `--dry-run`.
- Made source selection optional. Explicit `--source auto` still requires a known installation.
- Detect missing reply numbers during ask, inbox, wait and read.
- Added `list`, `last` and `reply`, and short IDs for `read`, `wait`, `watch` and `reply`.
- Added `watch`, which reports each new reply or task and keeps its place across restarts.
- Added `init`, a guided setup that can be resumed and sends a test only after confirmation.
- Added `--title`, an optional label kept only in local history.
- CI also runs on macOS.
- Fixed `setup` hanging on Windows when an agent ran it without a terminal.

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
