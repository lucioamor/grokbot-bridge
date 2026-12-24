# npm package checks

Run from a clean checkout with Python 3.11+, Node.js 20+ and npm. No registry access required.

1. Run `python -B -m unittest discover -s tests -v` and `npm test`.
2. Check that both native manifests and `package.json` agree on the version.
3. Inspect `npm pack --dry-run --json --ignore-scripts`. Ship the CLI, Python scripts, canonical skill, documentation and license only.
4. Smoke test the packed archive: `npm pack --ignore-scripts`, then `npx --offline --yes --ignore-scripts --package=/absolute/path/grokbot-dock-<version>.tgz grokbot-dock --help`. Verify installation in a temporary absolute directory using `install --client demo --skills-dir PATH`. Run the installed helper with `--source auto` and `--dry-run` outside the checkout.
5. Before a registry release, confirm package name ownership, intended npm account and explicit publication approval. GitHub CI never publishes to npm.

For a local rehearsal run `npm publish --dry-run --offline --ignore-scripts grokbot-dock-0.7.0.tgz`. Confirm that the repository URL matches the active GitHub slug. Registry acceptance is only determined on publication.

## Publishing

```sh
npm login
npm publish --ignore-scripts grokbot-dock-0.7.0.tgz
git tag v0.7.0
git push origin main v0.7.0
```

Then create the GitHub release from the tag with the `CHANGELOG.md` entry. A published npm version cannot be overwritten.

The CLI copies standalone skill files, so those installations survive npm cache changes. Native plugins come from the GitHub marketplace or a permanent checkout.
