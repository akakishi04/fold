param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C361 {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -lt [version]'7.3') {
    Skip-C361 'POWERSHELL_7_3_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C361 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c361_execution.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-C361 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null; $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { Skip-C361 'C361_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c361-frozen-precision-runtime-r2-' + $id)
$oldEncoding = $env:PYTHONIOENCODING
$oldPwsh = $env:FOLD_TEST_PWSH
$failure = $null
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $env:FOLD_TEST_PWSH = Join-Path $PSHOME 'pwsh.exe'
    # Preflight requires retained artifacts and reviewed complete source. No
    # download, fit, separate test-only handoff or automatic retry is performed.
    $reserved = $false
    try {
        & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\reserve')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode reserve
        $reserved = ($LASTEXITCODE -eq 0)
    }
    catch { Write-Output "c361_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) { Skip-C361 'C361_PREFLIGHT_SKIPPED'; return }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = C361-FROZEN-PRECISION-RUNTIME'
            Write-Output 'execution_revision = C361-R2'
            Write-Output 'scientific_execution_requested = True'
            Write-Output 'scientific_training_requested = False'
            Write-Output 'existing_model_training_requested = False'
            Write-Output 'parent_model_owner_identities = 9'
            Write-Output 'measurement_jobs_requested = 36'
            Write-Output 'automatic_retry = False'
            Write-Output 'memory_sessions_requested = False'
            Write-Output "scientific_execution_head = $ExpectedHead"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C361 execution failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry."
            }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        # Publish after the whole prerequisite/measurement/verifier pipeline closes.
        # A numerical FAIL can be valid; execution errors preserve their logs too.
        try {
            Write-Output 'execution_log_publish_attempted = True'
            & $Publisher -ExperimentId C361 -LogPath $log -ExecutionHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "C361 execution and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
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
