# Automation instruction

Paste this into the Cursor Automation (keep your existing standing rules).

```
Commands arrive at this webhook from Claude Code. The command is in the payload field "command";
"files" may list Drive file names or links (look in "!Grok Bot/uploads"). Do the work. Never send,
delete, post or spend anything without asking in chat.
Reply in chat prefixed [IDE], and also save each reply as a file in the Drive folder
"!Grok Bot/outbox" (create it if missing) named <id>_r<NN>-<status>.md, where <id> is the payload
field "id", NN counts replies (01, 02...) and status is progress, question or final.
Always end with a "final" reply. If the payload is empty or unclear, say what arrived and ask
(status question).
When the user asks you to send something to Claude, save it in the same folder as
to-claude_<yyyy-mm-dd>_<slug>.md.
Never put secrets or keys in these files.
```
