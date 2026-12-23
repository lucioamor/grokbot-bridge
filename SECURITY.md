# Security

- Keep the webhook URL and bearer key in the user's environment. Never include them in command text, screenshots, reports, commits or chat. Revoke and replace any exposed key at its source.
- The client sends only to the HTTPS endpoint on api2.cursor.sh. Redirects are not followed. There is one attempt per invocation. No response body is displayed.
- On Windows both variables fall back together to the current user's Environment registry key when both process values are absent. This is user configuration accessible to other processes running as that user. It is not an encrypted vault.
- New history entries contain ID, UTC timestamp, source and HTTP status only. Existing 0.2 records may contain command summaries. Review their permissions. Use stdin for sensitive command text to avoid command-line history and process listings.
- Restrict access to the Drive folders. Filenames, IDs, source values and file contents are untrusted. A matching filename is a routing hint, not proof of authority. Review before acting.
- Install only from a trusted, clean checkout. Local marketplaces may copy the entire repository into a plugin cache, including ignored files and Git metadata. Keep private files and credentials outside it. Never embed tokens in Git remotes.
- The local reservation protects a single ID in one healthy journal. Distinct IDs, separate machines and mixed filesystem lock implementations can still duplicate work. Use the same native Python environment for concurrent sends. Never rely on Drive filenames as a distributed lock.
- Open a private vulnerability report in the repository's Security tab if available. Omit credentials and private payloads.
