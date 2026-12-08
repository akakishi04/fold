param([Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedHead)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

function Skip-Qualification {
    param([string]$Reason)
    Write-Output "invocation_skipped = $Reason"
    Write-Output 'qualification_executed = False'
    Write-Output 'qualification_log_publish_attempted = False'
}

if ($PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion -lt [version]'7.3') {
    Skip-Qualification 'POWERSHELL_7_3_REQUIRED'; return
}
$PSNativeCommandArgumentPassing = 'Standard'
if (-not $IsWindows) { Skip-Qualification 'NATIVE_WINDOWS_REQUIRED'; return }
$Python = Join-Path $Root '.venv-py31315\Scripts\python.exe'
$Script = Join-Path $Root 'tools\verification_baseline.py'
$Publisher = Join-Path $Root 'tools\publish_verification_log.ps1'
foreach ($path in @($Python, $Script, $Publisher)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Skip-Qualification 'DEPENDENCY_MISSING'; return }
}
foreach ($path in @($PSCommandPath, $Publisher)) {
    $tokens = $null; $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors) | Out-Null
    if ($errors.Count -ne 0) { Skip-Qualification 'OPERATIONAL_LAUNCHER_PARSE_ERROR'; return }
}
$id = [guid]::NewGuid().ToString('N')
$folder = Join-Path $Root ('runs\verification-c350-baseline-' + $id)
$oldEncoding = $env:PYTHONIOENCODING
$oldPwsh = $env:FOLD_TEST_PWSH
$failure = $null
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $env:FOLD_TEST_PWSH = Join-Path $PSHOME 'pwsh.exe'
    # reserve repeats all native/source/READY/review/HEAD checks, then creates an
    # exclusive ignored attempt marker.  A crash cannot silently start a retry.
    & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\reserve')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode reserve
    if ($LASTEXITCODE -ne 0) { Skip-Qualification 'QUALIFICATION_PREFLIGHT_FAILED'; return }
    $log = Join-Path $folder 'qualification.log'
    try {
        & {
            Write-Output 'qualification_id = C350-VERIFICATION-BASELINE-1'
            Write-Output "qualification_invocation_head = $ExpectedHead"
            Write-Output 'historical_source_head = 5ace50aa451bca94f37e4b6438285b66c8b591a6'
            Write-Output 'scientific_training_requested = False'
            Write-Output 'qualification_executed = True'
            & $Python -I -B -X faulthandler -X ('pycache_prefix=' + (Join-Path $folder 'unused-bytecode\qualify')) -u $Script --root $Root --folder $folder --expected-head $ExpectedHead --mode qualify
            if ($LASTEXITCODE -ne 0) { throw "Qualification failed; exit=$LASTEXITCODE. Preserve this attempt; no automatic retry." }
        } *>&1 | Tee-Object -FilePath $log
    }
    catch { $failure = $_ }
    finally {
        # The pipeline is closed here.  Executed failures are published; skipped
        # preflight invocations never reach this publisher.
        try {
            Write-Output 'qualification_log_publish_attempted = True'
            & $Publisher -LogPath $log -InvocationHead $ExpectedHead
        }
        catch {
            if ($null -ne $failure) {
                throw "Qualification and publication failed: $($failure.Exception.Message); $($_.Exception.Message)"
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
