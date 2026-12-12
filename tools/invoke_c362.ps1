param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C362 {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -lt [version]'7.3') {
    Skip-C362 'POWERSHELL_7_3_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C362 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c362_execution.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-C362 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null; $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { Skip-C362 'C362_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c362-shared-basis-byte-pilot-' + $id)
$oldEncoding = $env:PYTHONIOENCODING
$oldPwsh = $env:FOLD_TEST_PWSH
$failure = $null
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $env:FOLD_TEST_PWSH = Join-Path $PSHOME 'pwsh.exe'
    $reserved = $false
    try {
        & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\reserve')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode reserve
        $reserved = ($LASTEXITCODE -eq 0)
    }
    catch { Write-Output "c362_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) { Skip-C362 'C362_PREFLIGHT_SKIPPED'; return }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = C362-SHARED-BASIS-BYTE-PILOT'
            Write-Output 'execution_revision = C362-R0'
            Write-Output 'scientific_execution_requested = True'
            Write-Output 'scientific_training_requested = True'
            Write-Output 'new_training_owners = 6'
            Write-Output 'updates_per_owner = 512'
            Write-Output 'training_device = CPU'
            Write-Output 'training_dtype = float64'
            Write-Output 'TEST_neural_use = False'
            Write-Output 'memory_sessions_requested = False'
            Write-Output 'automatic_retry = False'
            Write-Output "scientific_execution_head = $ExpectedHead"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C362 execution failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry."
            }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        try {
            Write-Output 'execution_log_publish_attempted = True'
            & $Publisher -ExperimentId C362 -LogPath $log -ExecutionHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "C362 execution and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
            }
            throw
        }
    }
}
finally {
    $env:PYTHONIOENCODING = $oldEncoding
    $env:FOLD_TEST_PWSH = $oldPwsh
}
if ($null -ne $failure) { throw $failure }
