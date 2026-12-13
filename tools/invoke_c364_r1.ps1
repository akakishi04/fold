param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C364R1 {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -ne [version]'7.6.11') {
    Skip-C364R1 'REGISTERED_POWERSHELL_7_6_11_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C364R1 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c364_execution_r1.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-C364R1 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { Skip-C364R1 'C364_R1_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c364-r1-local-operator-consolidation-' + $id)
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
    catch { Write-Output "c364_r1_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) { Skip-C364R1 'C364_R1_PREFLIGHT_SKIPPED'; return }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = C364-LOCAL-OPERATOR-CONSOLIDATION'
            Write-Output 'execution_revision = C364-R1'
            Write-Output 'scientific_revision = C364-R0'
            Write-Output 'runtime_qualification_id = C364-RUNTIME-Q2'
            Write-Output 'runtime_qualification_scope = THIS_ATTEMPT'
            Write-Output 'runtime_qualification_acceptance = PENDING_EXTERNAL_REVIEW'
            Write-Output 'historical_q1_modified = False'
            Write-Output 'scientific_execution_requested = True'
            Write-Output 'scientific_training_requested = True'
            Write-Output 'training_device = CPU'
            Write-Output 'training_dtype = float64'
            Write-Output 'generated_held_out_evaluation = True'
            Write-Output 'parent_weights_consumed = False'
            Write-Output 'external_dataset_consumed = False'
            Write-Output 'automatic_retry = False'
            Write-Output "scientific_execution_head = $ExpectedHead"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C364 R1 execution failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry."
            }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        try {
            Write-Output 'execution_log_publish_attempted = True'
            & $Publisher -ExperimentId C364 -LogPath $log -ExecutionHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "C364 R1 execution and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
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
