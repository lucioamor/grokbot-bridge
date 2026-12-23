# Install from a trusted checkout. No webhook call or environment changes.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$id = 'grokbot-bridge@grokbot-bridge'
$version = (Get-Content -Raw -LiteralPath "$root/.codex-plugin/plugin.json" | ConvertFrom-Json).version
$codex = if (Get-Command codex.cmd -ErrorAction SilentlyContinue) { 'codex.cmd' } else { 'codex' }
foreach ($tool in @('python','claude',$codex)) { Get-Command $tool -ErrorAction Stop | Out-Null }
function Invoke-BridgeSetup {
    param([string]$Program, [string[]]$Arguments)
    $result = & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed during setup ($LASTEXITCODE). $result" }
    return $result
}
Invoke-BridgeSetup python @('-I','-X','utf8',"$root/scripts/bridge.py",'send','--source','codex','--dry-run','preview')
$markets = Invoke-BridgeSetup claude @('plugin','marketplace','list','--json') | ConvertFrom-Json
$market = $markets | Where-Object name -eq 'grokbot-bridge'
if ($market -and $market.installLocation -ne $root) {
    throw 'Another Claude marketplace uses this name. Review it before installing.'
}
if (!$market) { Invoke-BridgeSetup claude @('plugin','marketplace','add',$root) }
$installed = Invoke-BridgeSetup claude @('plugin','list','--json') | ConvertFrom-Json
$current = $installed | Where-Object { $_.id -eq $id -and $_.scope -eq 'user' }
if (!$current) {
    Invoke-BridgeSetup claude @('plugin','install',$id,'--scope','user')
} elseif ($current.version -ne $version) {
    Invoke-BridgeSetup claude @('plugin','update',$id,'--scope','user')
}
Invoke-BridgeSetup $codex @('plugin','marketplace','add',$root)
Invoke-BridgeSetup $codex @('plugin','add',$id)
$plugins = Invoke-BridgeSetup $codex @('plugin','list','--json') | ConvertFrom-Json
$cc = Invoke-BridgeSetup claude @('plugin','list','--json') | ConvertFrom-Json
if (!($cc | Where-Object { $_.id -eq $id -and $_.enabled -and $_.scope -eq 'user' -and $_.version -eq $version })) {
    throw 'Check Claude plugin version and enabled state.'
}
if (!($plugins.installed | Where-Object { $_.pluginId -eq $id -and $_.enabled -and $_.installed -and $_.version -eq $version })) {
    throw 'Check Codex plugin version and enabled state.'
}
Write-Host "Grok Bot Bridge $version enabled in both clients. Open new sessions."
