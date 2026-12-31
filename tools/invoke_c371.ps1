param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C371 {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'experiment_executed = False'
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

function Set-C371SessionEnvironment {
    param([hashtable]$Saved)
    # C371-P0 checks the inherited PATH in Python against the reviewed runtime.
    # Only the seven variables recorded as absent in Q1 are cleared here.
    $cleared = @()
    foreach ($key in @('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
            'OMP_DYNAMIC', 'MKL_DYNAMIC', 'KMP_DUPLICATE_LIB_OK', 'CUBLAS_WORKSPACE_CONFIG')) {
        $value = [Environment]::GetEnvironmentVariable($key, 'Process')
        if ($null -ne $value) {
            $Saved[$key] = $value
            Remove-Item -LiteralPath "Env:$key"
            $cleared += $key
        }
    }
    Write-Output "c371_session = path_source=inherited cleared=[$($cleared -join ',')]"
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -ne [version]'7.6.11') {
    Skip-C371 'REGISTERED_POWERSHELL_7_6_11_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C371 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c371_execution.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-C371 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { Skip-C371 'C371_R0_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c371-bit-replay-' + $id)
$oldEncoding = $env:PYTHONIOENCODING
$oldPwsh = $env:FOLD_TEST_PWSH
$oldConsoleEncoding = [Console]::OutputEncoding
$oldPipelineEncoding = $OutputEncoding
$failure = $null
$savedSession = @{}
try {
    # Python -I configures UTF-8 explicitly in main. Match PowerShell's native
    # pipeline decoder before Tee and restore this console setting on exit.
    $wireEncoding = [System.Text.UTF8Encoding]::new($false, $true)
    [Console]::OutputEncoding = $wireEncoding
    $OutputEncoding = $wireEncoding
    $env:PYTHONIOENCODING = 'utf-8'
    $env:FOLD_TEST_PWSH = Join-Path $PSHOME 'pwsh.exe'
    Set-C371SessionEnvironment -Saved $savedSession
    $reserved = $false
    $reserveExit = 1
    $preflightOutput = @()
    try {
        & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\reserve')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode reserve | Tee-Object -Variable preflightOutput
        $reserveExit = $LASTEXITCODE
        # A zero exit alone cannot authorize a measurement or its publication.
        $markers = @($preflightOutput | Where-Object { $_ -clike 'c371_preflight = *' })
        $reserved = ($reserveExit -eq 0 -and $markers.Count -eq 1 -and
            $markers[0] -cmatch '^c371_preflight = \{"reviewed_source_head":"[0-9a-f]{40}","status":"PASS"\}$' -and
            (Test-Path -LiteralPath $folder -PathType Container))
    }
    catch { Write-Output "c371_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) {
        Skip-C371 'C371_R0_PREFLIGHT_SKIPPED'
        if ($reserveExit -ne 0) { exit $reserveExit }
        exit 1
    }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = V5-B-BIT-REPLAY-DIAGNOSTIC'
            Write-Output 'execution_revision = C371-R0'
            Write-Output 'scientific_revision = C371-R0'
            Write-Output 'preflight_revision = C371-P0'
            Write-Output 'runtime_qualification_id = C371-BIT-RUNTIME-1'
            Write-Output 'runtime_qualification_scope = THIS_ATTEMPT'
            Write-Output 'runtime_qualification_acceptance = PENDING_EXTERNAL_REVIEW'
            Write-Output 'historical_q1_modified = False'
            Write-Output 'prior_c366_qualification_inherited = False'
            Write-Output 'prior_c367_qualification_inherited = False'
            Write-Output 'prior_c368_qualification_inherited = False'
            Write-Output 'prior_c369_qualification_inherited = False'
            Write-Output 'prior_c370_qualification_inherited = False'
            Write-Output 'scientific_execution_requested = True'
            Write-Output 'scientific_training_requested = False'
            Write-Output 'comparison_arithmetic = CPU-float64'
            Write-Output 'experiment_id = C371-v5b-bit-replay'
            Write-Output 'generated_bit_replay_diagnostic = True'
            Write-Output 'exposed_parent_evaluation = False'
            Write-Output 'parent_artifacts_consumed = False'
            Write-Output 'parent_neural_models_loaded = False'
            Write-Output 'external_dataset_consumed = False'
            Write-Output 'automatic_retry = False'
            Write-Output "scientific_execution_head = $ExpectedHead"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C371 R0 execution failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry."
            }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        try {
            Write-Output 'execution_log_publish_attempted = True'
            & $Publisher -ExperimentId C371 -LogPath $log -ExecutionHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "C371 R0 execution and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
            }
            throw
        }
    }
}
finally {
    foreach ($key in $savedSession.Keys) {
        Set-Item -LiteralPath "Env:$key" -Value $savedSession[$key]
    }
    $env:PYTHONIOENCODING = $oldEncoding
    $env:FOLD_TEST_PWSH = $oldPwsh
    $OutputEncoding = $oldPipelineEncoding
    [Console]::OutputEncoding = $oldConsoleEncoding
}
if ($null -ne $failure) { throw $failure }
