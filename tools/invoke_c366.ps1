param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-C366 {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'scientific_executed = False'
    Write-Output 'execution_log_publish_attempted = False'
}

function Get-C366PathDigest {
    param([string]$Value)
    $bytes = [Text.Encoding]::UTF8.GetBytes($Value)
    return [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
}

function Set-C366SessionEnvironment {
    param([hashtable]$Saved)
    # C366 P1. The accepted Q1 identity records a digest of PATH and seven
    # absent variables. The Python guard still checks the actual full identity.
    $pathDigest = 'b3d0cffbe6be5f587ee1699148bf76aa04b2c8e663af0cdd8ee2958c0fdb85a4'
    $pathSource = 'original'
    if ((Get-C366PathDigest $env:PATH) -cne $pathDigest) {
        $pathSource = 'unresolved'
        # Use only the ordinary Windows machine + user value, in that order.
        # If inaccessible or different, leave PATH alone for the diagnostic.
        try {
            $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
            $user = [Environment]::GetEnvironmentVariable('Path', 'User')
        }
        catch { $machine = $null }
        if (-not [string]::IsNullOrEmpty($machine)) {
            $candidate = $machine
            if (-not [string]::IsNullOrEmpty($user)) {
                if (-not $candidate.EndsWith(';')) { $candidate += ';' }
                $candidate += $user
            }
            if ((Get-C366PathDigest $candidate) -ceq $pathDigest) {
                $Saved['PATH'] = $env:PATH
                $env:PATH = $candidate
                $pathSource = 'restored'
            }
        }
    }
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
    Write-Output "c366_session = path_source=$pathSource cleared=[$($cleared -join ',')]"
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -ne [version]'7.6.11') {
    Skip-C366 'REGISTERED_POWERSHELL_7_6_11_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-C366 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\c366_execution.py'
$Publisher = Join-Path $Root 'tools\publish_experiment_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-C366 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { Skip-C366 'C366_R0_LAUNCHER_PARSE_ERROR'; return }
}

$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\c366-structured-operator-' + $id)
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
    Set-C366SessionEnvironment -Saved $savedSession
    $reserved = $false
    try {
        & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\reserve')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode reserve
        $reserved = ($LASTEXITCODE -eq 0)
    }
    catch { Write-Output "c366_preflight_error = $($_.Exception.Message)" }
    if (-not $reserved) { Skip-C366 'C366_R0_PREFLIGHT_SKIPPED'; return }

    $log = Join-Path $folder 'execution.log'
    try {
        & {
            Write-Output 'execution_role = C366-STRUCTURED-POSITIVE-TRANSFER'
            Write-Output 'execution_revision = C366-R0'
            Write-Output 'scientific_revision = C366-R0'
            Write-Output 'runtime_qualification_id = C366-OPERATOR-RUNTIME-1'
            Write-Output 'runtime_qualification_scope = THIS_ATTEMPT'
            Write-Output 'runtime_qualification_acceptance = PENDING_EXTERNAL_REVIEW'
            Write-Output 'historical_q1_modified = False'
            Write-Output 'scientific_execution_requested = True'
            Write-Output 'scientific_training_requested = False'
            Write-Output 'comparison_arithmetic = CPU-float64'
            Write-Output 'generated_held_out_evaluation = True'
            Write-Output 'exposed_parent_evaluation = False'
            Write-Output 'parent_artifacts_consumed = False'
            Write-Output 'parent_neural_models_loaded = False'
            Write-Output 'external_dataset_consumed = False'
            Write-Output 'automatic_retry = False'
            Write-Output "scientific_execution_head = $ExpectedHead"
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\run')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode run
            if ($LASTEXITCODE -ne 0) {
                throw "C366 R0 execution failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry."
            }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        try {
            Write-Output 'execution_log_publish_attempted = True'
            & $Publisher -ExperimentId C366 -LogPath $log -ExecutionHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "C366 R0 execution and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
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
