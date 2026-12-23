param(
  [Parameter(Mandatory)][string]$Command,
  [string[]]$Files = @(),
  [ValidateSet('claude-code','codex','grok-build','antigravity','devin')][string]$Source = 'claude-code',
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$python = if (Get-Command python -ErrorAction SilentlyContinue) { 'python' } else { 'python3' }
$options = @()
if ($DryRun) { $options += '--dry-run' }
& $python -I -X utf8 "$PSScriptRoot/bridge.py" send --source $Source @options -- $Command @Files
exit $LASTEXITCODE
