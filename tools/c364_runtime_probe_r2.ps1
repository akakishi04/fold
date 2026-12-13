param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$Folder,
    [Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$PSNativeCommandArgumentPassing = 'Standard'
Set-StrictMode -Version Latest
$request = Get-Content -LiteralPath (Join-Path $Folder 'request.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ($request.schema -cne 'fold-c364-powershell-probe-request-v1' -or $request.invocation_head -cne $ExpectedHead) {
    throw 'Probe request identity mismatch'
}
if ($PSVersionTable.PSEdition -cne 'Core' -or $PSVersionTable.PSVersion.ToString() -cne $request.version) {
    throw 'Probe requires the explicitly requested PowerShell runtime'
}
$targets = @()
foreach ($item in $request.targets) {
    $path = Join-Path $Root $item.path
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { throw ('Target syntax failure: ' + $item.path) }
    $sha = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($sha -cne $item.sha256) { throw 'AST-probed source hash mismatch' }
    $targets += [ordered]@{ path = $item.path; sha256 = $sha }
}
$pythonSource = @'
import json, os, pathlib, sys
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="strict")
value = dict(arguments=sys.argv[2:], environment=os.environ.get('FOLD_C364_PROBE_VALUE'),
             isolated=sys.flags.isolated, write_bytecode=not sys.dont_write_bytecode,
             stdout_encoding=sys.stdout.encoding, stderr_encoding=sys.stderr.encoding)
with pathlib.Path(sys.argv[1]).open('x', encoding='utf-8', newline='\n') as stream:
    json.dump(value, stream, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
    stream.write('\n')
print('C364 日本語 stdout', flush=True)
print('C364 日本語 stderr', file=sys.stderr, flush=True)
sys.exit(23)
'@
$pythonFile = Join-Path $Folder 'interface-child.py'
$pythonSource | Set-Content -LiteralPath $pythonFile -Encoding utf8NoBOM -NoNewline
$resultFile = Join-Path $Folder 'python-result.json'
$logFile = Join-Path $Folder 'interface.log'
$cache = Join-Path $Folder 'unused-bytecode'
if (Test-Path -LiteralPath $cache) { throw 'Probe bytecode prefix already exists' }
$oldProbe = $env:FOLD_C364_PROBE_VALUE
$oldEncoding = $env:PYTHONIOENCODING
$script:probeExit = $null
$caught = $false
$finalized = $false
try {
    $env:FOLD_C364_PROBE_VALUE = $request.environment
    $env:PYTHONIOENCODING = 'utf-8'
    & {
        & $request.python -I -B -X ('pycache_prefix=' + $cache) -u $pythonFile $resultFile @($request.arguments)
        $script:probeExit = $LASTEXITCODE
        if ($script:probeExit -ne 23) { throw 'Unexpected native exit code' }
        throw 'C364_EXPECTED_INTERFACE_STOP'
    } *>&1 | Tee-Object -FilePath $logFile | Out-Null
}
catch {
    if ($_.Exception.Message -cne 'C364_EXPECTED_INTERFACE_STOP') { throw }
    $caught = $true
}
finally {
    $env:FOLD_C364_PROBE_VALUE = $oldProbe
    $env:PYTHONIOENCODING = $oldEncoding
    $finalized = $true
}
$result = Get-Content -LiteralPath $resultFile -Raw -Encoding utf8 | ConvertFrom-Json
$log = Get-Content -LiteralPath $logFile -Raw -Encoding utf8
$value = [ordered]@{
    schema = 'fold-c364-powershell-interface-v1'
    invocation_head = $ExpectedHead
    powershell_version = $PSVersionTable.PSVersion.ToString()
    powershell_executable = (Join-Path $PSHOME $(if ($IsWindows) { 'pwsh.exe' } else { 'pwsh' }))
    pid = $PID
    targets = $targets
    arguments = @($result.arguments)
    environment = $result.environment
    isolated = $result.isolated
    write_bytecode = $result.write_bytecode
    stdout_encoding = $result.stdout_encoding
    stderr_encoding = $result.stderr_encoding
    native_exit_code = $script:probeExit
    catch_seen = $caught
    finally_seen = $finalized
    stdout_seen = $log.Contains('C364 日本語 stdout')
    stderr_seen = $log.Contains('C364 日本語 stderr')
}
$value | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $Folder 'interface.json') -Encoding utf8NoBOM
Write-Output 'c364_powershell_interface_probe = PASS'
