#requires -Version 7.3
[CmdletBinding()]
param(
    [string]$ExpectedHead,
    [string]$AttemptFolder = '.\runs\c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a',
    [switch]$AcceptProcDumpEula
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-C347ProbeToolConfiguration {
    return @{
        Url = 'https://download.sysinternals.com/files/Procdump.zip'
        ZipSha256 = '5fe68e81632f13188930affff20a9a9910170bae654360850d3108cead708a2d'
        ZipBytes = 1295601
        ExeSha256 = '22c2a2b09ade73a342a18dab838354385f73fc98e324b9903fd61fff949c5124'
        ExeBytes = 743752
        EulaSha256 = '8329bcbadc7f81539a4969ca13f0be5b8eb7652b912324a1926fc9bfb6ec005a'
        EulaBytes = 7490
    }
}

function Write-C347ExclusiveJson {
    param([string]$Path, [object]$Value)
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Value | ConvertTo-Json -Depth 30 -Compress) + "`n")
    $stream = [IO.File]::Open($Path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
}

function Assert-C347OrdinaryPath {
    param([string]$Path, [bool]$Directory)
    $item = Get-Item -LiteralPath $Path -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or $item.PSIsContainer -ne $Directory) {
        throw "Expected an ordinary path: $Path"
    }
}

function Assert-C347FileHash {
    param([string]$Path, [long]$Bytes, [string]$Sha256)
    Assert-C347OrdinaryPath -Path $Path -Directory $false
    if ((Get-Item -LiteralPath $Path).Length -ne $Bytes -or
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Sha256) {
        throw "Pinned tool bytes differ: $Path"
    }
}

function Install-C347ProbeTool {
    param(
        [string]$Folder,
        [hashtable]$Configuration = (Get-C347ProbeToolConfiguration),
        [scriptblock]$Download = {
            param($Uri, $Target)
            Invoke-WebRequest -Uri $Uri -OutFile $Target -TimeoutSec 45 -MaximumRedirection 0 | Out-Null
        },
        [scriptblock]$ReadSignature = { param($Path) Get-AuthenticodeSignature -LiteralPath $Path }
    )
    Assert-C347OrdinaryPath -Path $Folder -Directory $true
    $bin = Join-Path $Folder 'bin'
    New-Item -ItemType Directory -Path $bin -ErrorAction Stop | Out-Null
    $archive = Join-Path $bin 'Procdump.zip'
    & $Download $Configuration.Url $archive | Out-Null
    Assert-C347FileHash $archive $Configuration.ZipBytes $Configuration.ZipSha256
    $zip = [IO.Compression.ZipFile]::OpenRead($archive)
    try {
        foreach ($name in @('procdump64.exe', 'Eula.txt')) {
            $entries = @($zip.Entries | Where-Object { $_.FullName -ceq $name })
            if ($entries.Count -ne 1) { throw "Expected one exact archive entry: $name" }
            $expectedBytes = if ($name -ceq 'procdump64.exe') { $Configuration.ExeBytes } else { $Configuration.EulaBytes }
            if ($entries[0].Length -ne $expectedBytes) { throw "Archive entry size differs: $name" }
            $source = $entries[0].Open()
            $destination = [IO.File]::Open((Join-Path $bin $name), [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
            try {
                $source.CopyTo($destination)
            } finally {
                $destination.Dispose()
                $source.Dispose()
            }
        }
    } finally { $zip.Dispose() }
    $executable = Join-Path $bin 'procdump64.exe'
    $eula = Join-Path $bin 'Eula.txt'
    Assert-C347FileHash $executable $Configuration.ExeBytes $Configuration.ExeSha256
    Assert-C347FileHash $eula $Configuration.EulaBytes $Configuration.EulaSha256
    $signature = & $ReadSignature $executable
    if ([string]$signature.Status -cne 'Valid' -or $null -eq $signature.SignerCertificate -or
        [string]$signature.SignerCertificate.Subject -notmatch '^CN=Microsoft Corporation(,|$)' -or
        [string]::IsNullOrWhiteSpace([string]$signature.SignerCertificate.Thumbprint)) {
        throw 'ProcDump must have a valid Microsoft Corporation Authenticode signature'
    }
    $receipt = [ordered]@{
        schema = 'fold-c347-native-probe-tool-v1'
        source_url = $Configuration.Url
        zip_sha256 = $Configuration.ZipSha256
        zip_bytes = $Configuration.ZipBytes
        executable_sha256 = $Configuration.ExeSha256
        executable_bytes = $Configuration.ExeBytes
        eula_sha256 = $Configuration.EulaSha256
        signature_status = [string]$signature.Status
        signer_subject = [string]$signature.SignerCertificate.Subject
        signer_thumbprint = [string]$signature.SignerCertificate.Thumbprint
        file_version = [Diagnostics.FileVersionInfo]::GetVersionInfo($executable).FileVersion
        collected_utc = [DateTime]::UtcNow.ToString('o')
        operational_network_used = $true
        eula_acceptance_requested = $true
    }
    Write-C347ExclusiveJson -Path (Join-Path $Folder 'tool-receipt.json') -Value $receipt
    return $executable
}

function Invoke-C347ProbeGit {
    param([string]$Root, [string[]]$Arguments)
    $lines = @(& git -C $Root @Arguments)
    if ($LASTEXITCODE -ne 0) { throw 'Git preflight failed' }
    return ($lines -join "`n").Trim()
}

function Assert-C347ProbeRepository {
    param([string]$Root, [string]$Head)
    if ($Head -cnotmatch '^[0-9a-f]{40}$') { throw 'Supply the reviewed 40-character ExpectedHead' }
    if ((Invoke-C347ProbeGit $Root @('rev-parse', 'HEAD')) -cne $Head -or
        (Invoke-C347ProbeGit $Root @('branch', '--show-current')) -cne 'feat/sft-target-loss') {
        throw 'C347 probe branch or ExpectedHead mismatch'
    }
    if ((Invoke-C347ProbeGit $Root @('status', '--porcelain', '--untracked-files=no')).Length -ne 0) {
        throw 'C347 probe requires a clean tracked tree'
    }
    $text = [IO.File]::ReadAllText((Join-Path $Root 'docs/experiment-ledger-and-handoff.md'), [Text.Encoding]::UTF8)
    $section = [regex]::Match($text, '(?ms)^## Formal state\s+(.*?)(?=^## |\z)')
    $active = [regex]::Matches($section.Groups[1].Value, 'C(\d{3}) ACTIVE / (?:NOT YET JUDGED|INVALID ATTEMPT RECOVERY)')
    if (-not $section.Success -or $active.Count -ne 1 -or $active[0].Groups[1].Value -cne '347') {
        throw 'C347 must be the unique ACTIVE experiment'
    }
}

function Invoke-C347NativeProbe {
    param([string]$Head, [string]$Attempt, [bool]$AcceptEula)
    if (-not $AcceptEula) { throw 'The explicit -AcceptProcDumpEula switch is required for the Microsoft ProcDump license' }
    if (-not $IsWindows -or [Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() -cne 'X64') {
        throw 'This native probe requires Windows x64'
    }
    $root = Split-Path -Parent $PSScriptRoot
    Assert-C347ProbeRepository $root $Head
    $python = Join-Path $root '.venv-py31315/Scripts/python.exe'
    $runs = Join-Path $root 'runs'
    Assert-C347OrdinaryPath $runs $true
    $folder = Join-Path $runs ('c347-native-probe-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $folder -ErrorAction Stop | Out-Null
    return Invoke-C347PreparedNativeProbe -Root $root -Head $Head -Attempt $Attempt -Folder $folder -Python $python
}

function Invoke-C347PreparedNativeProbe {
    param([string]$Root, [string]$Head, [string]$Attempt, [string]$Folder, [string]$Python)
    $controller = Join-Path $Root 'tools/c347_native_probe.py'
    $parser = Join-Path $Root 'tools/c347_native_dump.py'
    $coreInvoked = $false
    try {
        Assert-C347OrdinaryPath $Python $false
        & $Python -B -c 'import sys;from pathlib import Path;assert sys.version_info[:3]==(3,13,15),sys.version;[compile(Path(p).read_text(encoding="utf-8"),p,"exec") for p in sys.argv[1:]]' $controller $parser | Out-Host
        if ($LASTEXITCODE -ne 0) { throw 'Native Python version or probe source compile preflight failed' }
        Write-Host 'phase = procdump_tool_verification'
        $procdump = Install-C347ProbeTool -Folder $Folder
        Assert-C347ProbeRepository $Root $Head
        $coreInvoked = $true
        & $Python -B -X faulthandler -u $controller --expected-head $Head --attempt-folder $Attempt --folder $Folder --procdump $procdump | Out-Host
        $code = $LASTEXITCODE
        if (-not (Test-Path -LiteralPath (Join-Path $Folder 'report.json') -PathType Leaf)) {
            throw "Native probe returned without report.json; exit=$code"
        }
        return $code
    } catch {
        $reportPath = Join-Path $Folder 'report.json'
        if (-not (Test-Path -LiteralPath $reportPath)) {
            $report = [ordered]@{
                schema = 'fold-c347-native-probe-bootstrap-v1'
                status = 'PREFLIGHT_FAILED'
                expected_head = $Head
                created_utc = [DateTime]::UtcNow.ToString('o')
                error = $_.Exception.Message
                controller_invoked = $coreInvoked
                test_execution_status = $(if ($coreInvoked) { 'UNKNOWN' } else { 'NOT_STARTED' })
                scientific_experiment_executed = $false
                publication_attempted = $false
                retry_authorized = $false
            }
            Write-C347ExclusiveJson $reportPath $report
        }
        Write-Host "report_path = $reportPath"
        Write-Host ('report_sha256 = ' + (Get-FileHash -LiteralPath $reportPath -Algorithm SHA256).Hash.ToLowerInvariant())
        Write-Error -Message $_.Exception.Message -ErrorAction Continue
        return 2
    }
}

if ($MyInvocation.InvocationName -ne '.') {
    $tokens = $null
    $parseErrors = $null
    [Management.Automation.Language.Parser]::ParseFile($PSCommandPath, [ref]$tokens, [ref]$parseErrors) | Out-Null
    if ($parseErrors.Count -ne 0) { throw 'C347 native probe launcher syntax preflight failed' }
    $code = Invoke-C347NativeProbe -Head $ExpectedHead -Attempt $AttemptFolder -AcceptEula $AcceptProcDumpEula.IsPresent
    exit $code
}
