# Security

- Store webhook URL and bearer key with `setup` (OS secret store) or in environment variables. Other processes running as your user can still read either. Never expose either in commands, screenshots, reports, commits or chat. Rotate exposed credentials immediately.
- One HTTPS attempt to api2.cursor.sh per invocation. No redirects or response body output.
- Order: process variables, then the OS secret store, then (Windows) user registry variables. URL and key always come from the same place.
- `ask` and `read` return bot-written text. It is untrusted data, marked as such, and size-capped. It is not an approval.
- Keep MCP approval prompts enabled for both `grokbot_send` and `grokbot_ask`. Each can submit a live request.
- A local hourly limit and `GROKBOT_SEND_DISABLED` reduce runaway loops. They are safety rails, not access control: a process with shell access can change them.
- Restrict history access. New rows store ID, UTC timestamp, source and HTTP status, plus the bot name, continued ID and `--title` when used. Titles are plain text on disk: keep secrets out of them. Older rows may include summaries. Use stdin for sensitive text to avoid shell history and process listings.
- Keep Drive private. Never trust filenames, IDs, sources or contents as authorization. Review before acting.
- Source IDs route tasks only. Agents sharing an OS account may share history, Drive and credentials. Use separate OS accounts for separate trust boundaries. A custom client ID or separate skill directory provides no access control.
- Install from a trusted, clean checkout. Marketplaces may cache ignored files and Git metadata. Keep secrets and private files outside the checkout. Never embed tokens in remotes.
- Replay protection covers one ID in one healthy journal. Different IDs, machines or locking systems can duplicate work. Use one native Python environment for concurrent sends. Drive filenames cannot lock distributed workers.
- Report vulnerabilities privately through the repository’s Security tab when available. Omit credentials and private payloads.
