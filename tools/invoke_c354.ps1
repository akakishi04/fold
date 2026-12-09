param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C354 {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -lt [version]'7.3') {
    Skip-C354 'POWERSHELL_7_3_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C354 'NATIVE_WINDOWS_REQUIRED'; return }

$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c354_execution.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-C354 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null; $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors) | Out-Null
    if ($errors.Count -ne 0) { Skip-C354 'C354_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c354-text-memory-commands-' + $id)
$oldEncoding = $env:PYTHONIOENCODING
$oldPwsh = $env:FOLD_TEST_PWSH
$failure = $null
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $env:FOLD_TEST_PWSH = Join-Path $PSHOME 'pwsh.exe'

    # Reserve verifies the native runtime, accepted baseline, current source,
    # ACTIVE state and independent review before claiming an exclusive attempt.
    # A skipped invocation never opens the formal log or enters its publisher.
    $reserved = $false
    try {
        & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\reserve')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode reserve
        $reserved = ($LASTEXITCODE -eq 0)
    }
    catch { Write-Output "c354_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) { Skip-C354 'C354_PREFLIGHT_FAILED'; return }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = C354-TEXT-MEMORY-COMMANDS'
            Write-Output 'scientific_execution_requested = True'
            Write-Output 'scientific_training_requested = True'
            Write-Output 'existing_model_training_requested = False'
            Write-Output "scientific_execution_head = $ExpectedHead"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C354 execution failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry."
            }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        # The pipeline is closed before the unchanged publisher reads its log.
        # A scientific negative is execution-valid; the Python runner owns that
        # verdict. Execution failures retain their attempt and are published too.
        try {
            Write-Output 'execution_log_publish_attempted = True'
            & $Publisher -ExperimentId C354 -LogPath $log -ExecutionHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "C354 execution and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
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
