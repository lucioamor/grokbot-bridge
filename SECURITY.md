# Security

- Store webhook URL and bearer key in user environment variables. Never expose either in commands, screenshots, reports, commits or chat. Rotate exposed credentials immediately.
- One HTTPS attempt to api2.cursor.sh per invocation. No redirects or response body output.
- Windows reads both user registry values only if both process variables are absent. Other processes under that account can read them.
- Restrict history access. New rows store ID, UTC timestamp, source and HTTP status. Older rows may include summaries. Use stdin for sensitive text to avoid shell history and process listings.
- Keep Drive private. Never trust filenames, IDs, sources or contents as authorization. Review before acting.
- Source IDs route tasks only. Agents sharing an OS account may share history, Drive and credentials. Use separate OS accounts for separate trust boundaries. A custom client ID or separate skill directory provides no access control.
- Install from a trusted, clean checkout. Marketplaces may cache ignored files and Git metadata. Keep secrets and private files outside the checkout. Never embed tokens in remotes.
- Replay protection covers one ID in one healthy journal. Different IDs, machines or locking systems can duplicate work. Use one native Python environment for concurrent sends. Drive filenames cannot lock distributed workers.
- Report vulnerabilities privately through the repository’s Security tab when available. Omit credentials and private payloads.
