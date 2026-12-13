param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C364RuntimeDiagnostic {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'diagnostic_executed = False'
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -lt [version]'7.3') {
    Skip-C364RuntimeDiagnostic 'POWERSHELL_7_3_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C364RuntimeDiagnostic 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c364_runtime_diagnostic.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        Skip-C364RuntimeDiagnostic 'DEPENDENCY_MISSING'; return
    }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { Skip-C364RuntimeDiagnostic 'DIAGNOSTIC_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c364-runtime-diagnostic-' + $id)
$oldEncoding = $env:PYTHONIOENCODING
$oldPwsh = $env:FOLD_TEST_PWSH
$failure = $null
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $env:FOLD_TEST_PWSH = Join-Path $PSHOME 'pwsh.exe'
    $reserved = $false
    try {
        & $Python -I -B -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\preflight')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode preflight
        $reserved = ($LASTEXITCODE -eq 0)
    }
    catch { Write-Output "c364_runtime_diagnostic_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) { Skip-C364RuntimeDiagnostic 'DIAGNOSTIC_PREFLIGHT_SKIPPED'; return }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = C364-RUNTIME-DIFF-DIAGNOSTIC-ONLY'
            Write-Output 'diagnostic_execution_requested = True'
            Write-Output 'scientific_executed = False'
            Write-Output 'scientific_result = NOT_JUDGED'
            Write-Output 'runtime_modified = False'
            Write-Output 'qualification_certificate_modified = False'
            Write-Output 'automatic_retry = False'
            Write-Output "diagnostic_execution_head = $ExpectedHead"
            Write-Output "diagnostic_output_folder = $folder"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C364 runtime diagnostic failed; exit=$LASTEXITCODE. Preserve this output and the original attempt."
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
                throw "C364 diagnostic and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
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
