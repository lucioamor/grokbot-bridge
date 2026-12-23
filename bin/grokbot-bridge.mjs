#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('../', import.meta.url));
const [action, ...args] = process.argv.slice(2);
const version = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')).version;

if (!action || ['help', '-h', '--help'].includes(action)) {
  console.log(`Grok Bot Bridge ${version} • Python 3.11+
  grokbot-bridge install grok-build antigravity devin hermes openclaw
  grokbot-bridge install --client my-agent --skills-dir ABSOLUTE_DIRECTORY
  grokbot-bridge doctor
  grokbot-bridge inbox --source my-agent --local
  grokbot-bridge send --source my-agent --dry-run -- preview
  grokbot-bridge new-id
Use a permanent checkout for Codex and Claude Code marketplaces.
No action runs without a subcommand. Use --help after a subcommand for details.`);
} else if (['-v', '--version'].includes(action)) {
  console.log(version);
} else if (['install', 'doctor', 'inbox', 'send', 'new-id', 'drive'].includes(action)) {
  const install = action === 'install';
  const script = join(root, 'scripts', install ? 'install_skills.py' : 'bridge.py');
  const python = process.platform === 'win32' ? 'python.exe' : 'python3';
  const result = spawnSync(python, ['-I', '-X', 'utf8', script, ...(install ? args : [action, ...args])],
    { cwd: root, stdio: 'inherit', shell: false });
  if (result.error) console.error('Cannot start Python. Check Python 3.11+ on PATH.');
  process.exitCode = result.status ?? 1;
} else {
  console.error('Unknown command. See --help.');
  process.exitCode = 2;
}
