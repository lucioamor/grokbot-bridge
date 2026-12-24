import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const cli = join(root, 'bin/grokbot-dock.mjs');
const run = (...args) => spawnSync(process.execPath, [cli, ...args], {
  cwd: tmpdir(), encoding: 'utf8', env: { ...process.env, GROKBOT_HOME: join(tmpdir(), 'dock-test-' + process.pid), GROKBOT_SEND_DISABLED: '1', GROKBOT_WEBHOOK_URL: '', GROKBOT_WEBHOOK_KEY: '' }
});

test('CLI defaults to help and propagates errors', () => {
  assert.match(run().stdout, /--dry-run/);
  assert.equal(run('--version').stdout.trim(), JSON.parse(readFileSync(join(root, 'package.json'))).version);
  assert.equal(run('unknown').status, 2);
  assert.notEqual(run('install', '--client', 'other', '--skills-dir', 'relative').status, 0);
  assert.notEqual(run('send', '--source', 'bad/id', '--dry-run', 'preview').status, 0);
});

test('custom install and dry run outside checkout', t => {
  const target = mkdtempSync(join(tmpdir(), 'bridge test '));
  t.after(() => rmSync(target, { recursive: true, force: true }));
  const result = run('install', '--client', 'sample-agent', '--skills-dir', target);
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(readFileSync(join(target, 'grokbot/SKILL.md')), readFileSync(join(root, 'skills/grokbot/SKILL.md')));
  const dry = run('send', '--source', 'sample-agent', '--dry-run', '--', 'Hello & world 🚀');
  assert.deepEqual(JSON.parse(dry.stdout), { source: 'sample-agent', files: 0, dryRun: true });
});

test('ask resolves source and previews without Drive or credentials', () => {
  const dry = run('ask', '--json', '--dry-run', '--', 'preview');
  assert.equal(dry.status, 0, dry.stderr);
  assert.deepEqual(JSON.parse(dry.stdout), { source: 'cli', files: 0, dryRun: true });
  const blocked = run('ask', '--async', '--json', '--', 'test');
  assert.equal(blocked.status, 1);
  assert.match(JSON.parse(blocked.stdout).error, /disabled/);
});

test('release metadata agrees across package, plugins and marketplaces', () => {
  const pkg = JSON.parse(readFileSync(join(root, 'package.json')));
  assert.equal(pkg.name, 'grokbot-dock');
  assert.deepEqual(pkg.bin, { 'grokbot-dock': 'bin/grokbot-dock.mjs' });
  for (const file of ['.claude-plugin/plugin.json', '.codex-plugin/plugin.json',
                      '.agents/plugins/marketplace.json', '.claude-plugin/marketplace.json']) {
    const manifest = JSON.parse(readFileSync(join(root, file)));
    assert.equal(manifest.name, pkg.name);
    if (manifest.plugins) assert.equal(manifest.plugins[0].name, pkg.name);
    else assert.equal(manifest.version, pkg.version);
  }
});
