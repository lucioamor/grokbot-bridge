# Install from a trusted checkout. No webhook call or environment changes.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$id = 'grokbot-dock@grokbot-dock'
$version = (Get-Content -Raw -LiteralPath "$root/.codex-plugin/plugin.json" | ConvertFrom-Json).version
$codex = if (Get-Command codex.cmd -ErrorAction SilentlyContinue) { 'codex.cmd' } else { 'codex' }
foreach ($tool in @('python','claude',$codex)) { Get-Command $tool -ErrorAction Stop | Out-Null }
function Invoke-DockSetup {
    param([string]$Program, [string[]]$Arguments)
    $result = & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed during setup ($LASTEXITCODE)." }
    return $result
}
Invoke-DockSetup python @('-I','-c','import sys; sys.exit(sys.version_info < (3,11))')
Invoke-DockSetup python @('-I','-X','utf8',"$root/scripts/bridge.py",'send','--source','codex','--dry-run','preview')
$catalog = Invoke-DockSetup $codex @('plugin','marketplace','list','--json') | ConvertFrom-Json
$local = $catalog.marketplaces | Where-Object name -eq 'grokbot-dock'
if ($local -and $local.root -ne $root) {
    throw 'Another Codex marketplace uses this name. Review it before installing.'
}
$markets = Invoke-DockSetup claude @('plugin','marketplace','list','--json') | ConvertFrom-Json
$market = $markets | Where-Object name -eq 'grokbot-dock'
if ($market -and $market.installLocation -ne $root) {
    throw 'Another Claude marketplace uses this name. Review it before installing.'
}
$installed = Invoke-DockSetup claude @('plugin','list','--json') | ConvertFrom-Json
if ($installed | Where-Object { $_.id -like 'grokbot-dock@*' -and ($_.id -ne $id -or $_.scope -ne 'user') }) {
    throw 'Review conflicting Claude installations before continuing.'
}
if (!$market) { Invoke-DockSetup claude @('plugin','marketplace','add',$root) }
$current = $installed | Where-Object { $_.id -eq $id -and $_.scope -eq 'user' }
if (!$current) {
    Invoke-DockSetup claude @('plugin','install',$id,'--scope','user')
} elseif ($current.version -ne $version) {
    Invoke-DockSetup claude @('plugin','update',$id,'--scope','user')
}
if ($current -and !$current.enabled) {
    Invoke-DockSetup claude @('plugin','enable',$id,'--scope','user')
}
if (!$local) { Invoke-DockSetup $codex @('plugin','marketplace','add',$root) }
Invoke-DockSetup $codex @('plugin','add',$id)
$plugins = Invoke-DockSetup $codex @('plugin','list','--marketplace','grokbot-dock','--json') | ConvertFrom-Json
$cc = Invoke-DockSetup claude @('plugin','list','--json') | ConvertFrom-Json
if (!($cc | Where-Object { $_.id -eq $id -and $_.enabled -and $_.scope -eq 'user' -and $_.version -eq $version })) {
    throw 'Check Claude plugin version and enabled state.'
}
if (!($plugins.installed | Where-Object { $_.pluginId -eq $id -and $_.enabled -and $_.installed -and $_.version -eq $version -and $_.source.path -eq $root })) {
    throw 'Check Codex plugin version and enabled state.'
}
Write-Host "GrokBot Dock $version enabled in both clients. Open new sessions."
