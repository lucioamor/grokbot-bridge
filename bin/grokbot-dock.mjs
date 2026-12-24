#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('../', import.meta.url));
const [action, ...args] = process.argv.slice(2);
const version = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')).version;
const bridgeActions = ['init', 'setup', 'forget', 'doctor', 'ask', 'reply', 'send', 'wait', 'read', 'list', 'last', 'watch', 'inbox', 'new-id', 'drive'];
const scripts = { install: 'install_skills.py', mcp: 'mcp_server.py' };

// The first interpreter that really is Python 3.11+. Windows may only have the `py` launcher,
// and its bare `python` can be a Microsoft Store stub.
function findPython() {
  const candidates = process.platform === 'win32'
    ? [['python.exe'], ['py.exe', '-3'], ['python3.exe']]
    : [['python3'], ['python']];
  const probe = 'import sys; sys.exit(sys.version_info < (3, 11))';
  return candidates.find(([command, ...options]) =>
    spawnSync(command, [...options, '-I', '-c', probe], { stdio: 'ignore', shell: false }).status === 0);
}

if (!action || ['help', '-h', '--help'].includes(action)) {
  console.log(`GrokBot Dock ${version} • Python 3.11+
  grokbot-dock init [--bot NAME]                 Guided setup
  grokbot-dock setup [--bot NAME] [--drive "ABSOLUTE/!Grok Bot"]
  grokbot-dock doctor
  grokbot-dock ask [--source NAME] [--bot NAME] [--async] [--json] [--timeout 600] -- "request"
  grokbot-dock ask --dry-run -- preview
  grokbot-dock list [--open] [--json]
  grokbot-dock last
  grokbot-dock reply ID "answer"
  grokbot-dock watch [ID] [--jsonl] [--timeout SECONDS]
  grokbot-dock send [--source my-agent] [--reply-to ID] [--bot NAME] -- "request"
  grokbot-dock wait ID [--source my-agent] [--timeout 600]
  grokbot-dock read ID [--source my-agent]
  grokbot-dock inbox [--source my-agent] --local
  grokbot-dock install grok-build antigravity devin hermes openclaw
  grokbot-dock install --client my-agent --skills-dir ABSOLUTE_DIRECTORY
  grokbot-dock mcp [--source my-agent]
  grokbot-dock forget [--bot NAME]
  grokbot-dock new-id
Use a permanent checkout or the GitHub marketplace for Codex and Claude Code plugins.
No action runs without a subcommand. Use --help after a subcommand for details.`);
} else if (['-v', '--version'].includes(action)) {
  console.log(version);
} else if (Object.hasOwn(scripts, action) || bridgeActions.includes(action)) {
  const script = join(root, 'scripts', scripts[action] ?? 'bridge.py');
  const python = findPython();
  if (!python) {
    console.error('Cannot start Python. Check Python 3.11+ on PATH.');
    process.exitCode = 1;
  } else {
    const [command, ...options] = python;
    const result = spawnSync(command,
      [...options, '-I', '-X', 'utf8', script, ...(scripts[action] ? args : [action, ...args])],
      { cwd: root, stdio: 'inherit', shell: false });
    process.exitCode = result.status ?? 1;
  }
} else {
  console.error('Unknown command. See --help.');
  process.exitCode = 2;
}
