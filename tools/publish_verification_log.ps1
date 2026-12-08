param(
    [Parameter(Mandatory = $true)][string]$LogPath,
    [Parameter(Mandatory = $true)][ValidatePattern('^[0-9a-f]{40}$')][string]$InvocationHead
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
$Branch = 'feat/sft-target-loss'
$QualificationId = 'C350-VERIFICATION-BASELINE-1'
$HistoricalHead = '5ace50aa451bca94f37e4b6438285b66c8b591a6'
$RelativeDirectory = 'docs/verification-run-logs/c350-baseline'

function Require-Condition {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) { throw $Message }
}

Require-Condition ($PSVersionTable.PSEdition -eq 'Core' -and $PSVersionTable.PSVersion -ge [version]'7.3') 'PowerShell Core >= 7.3 is required'
$PSNativeCommandArgumentPassing = 'Standard'
$actualBranch = git branch --show-current
Require-Condition ($LASTEXITCODE -eq 0 -and $actualBranch -eq $Branch) 'Wrong branch for verification publication'
$canonicalOrigins = @(
    'https://github.com/akakishi04/fold.git', 'https://github.com/akakishi04/fold',
    'git@github.com:akakishi04/fold.git', 'git@github.com:akakishi04/fold',
    'ssh://git@github.com/akakishi04/fold.git', 'ssh://git@github.com/akakishi04/fold'
)
$origins = @(git remote get-url --all origin)
Require-Condition ($LASTEXITCODE -eq 0 -and $origins.Count -eq 1 -and $origins[0] -cin $canonicalOrigins) 'Unexpected repository fetch origin'
$pushOrigins = @(git remote get-url --push --all origin)
Require-Condition ($LASTEXITCODE -eq 0 -and $pushOrigins.Count -eq 1 -and $pushOrigins[0] -cin $canonicalOrigins) 'Unexpected repository push origin'
$head = git rev-parse HEAD
Require-Condition ($LASTEXITCODE -eq 0 -and $head -eq $InvocationHead) 'Invocation HEAD changed before verification publication'
$dirty = @(git status --porcelain --untracked-files=no)
Require-Condition ($LASTEXITCODE -eq 0 -and $dirty.Count -eq 0) 'Tracked tree must be clean before verification publication'

$runsRoot = [IO.Path]::GetFullPath((Join-Path $Root 'runs'))
$resolvedLog = (Resolve-Path -LiteralPath $LogPath -ErrorAction Stop).Path
$fullLog = [IO.Path]::GetFullPath($resolvedLog)
$prefix = $runsRoot + [IO.Path]::DirectorySeparatorChar
Require-Condition ($fullLog.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) 'Only a log under the ignored runs directory may be published'
$item = Get-Item -LiteralPath $fullLog -Force
Require-Condition ($item -is [IO.FileInfo]) 'Verification log must be a file'
while ($null -ne $item -and ($item.FullName -eq $runsRoot -or $item.FullName.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase))) {
    Require-Condition (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'Verification log path must not contain a link or junction'
    if ($item -is [IO.DirectoryInfo]) { $item = $item.Parent } else { $item = $item.Directory }
}

$bytes = [IO.File]::ReadAllBytes($fullLog)
Require-Condition ($bytes.Length -gt 0 -and $bytes.Length -le 10MB) 'Verification log must be nonempty and <= 10 MiB'
$encoding = [Text.UTF8Encoding]::new($false, $true)
$content = $encoding.GetString($bytes)
Require-Condition (-not [string]::IsNullOrWhiteSpace($content) -and -not $content.Contains([char]0)) 'Verification log must be nonempty UTF-8 text'

foreach ($entry in @(
    @('qualification_id', $QualificationId),
    @('qualification_invocation_head', $InvocationHead),
    @('historical_source_head', $HistoricalHead)
)) {
    $pattern = '(?m)^' + [regex]::Escape($entry[0]) + '[ \t]*=[ \t]*(?<value>[^\r\n]*)\r?$'
    $matches = [regex]::Matches($content, $pattern)
    Require-Condition ($matches.Count -gt 0) ('Missing verification log identity: ' + $entry[0])
    foreach ($match in $matches) {
        Require-Condition ($match.Groups['value'].Value -cin @($entry[1], ('"' + $entry[1] + '"'))) ('Verification log identity mismatch: ' + $entry[0])
    }
}
$trainingMatches = [regex]::Matches($content, '(?m)^scientific_training_requested[ \t]*=[ \t]*(?<value>[^\r\n]*)\r?$')
Require-Condition ($trainingMatches.Count -gt 0) 'Verification log must explicitly declare no scientific training'
foreach ($match in $trainingMatches) {
    Require-Condition ($match.Groups['value'].Value -cin @('False', 'false')) 'Verification log contains an incompatible scientific training declaration'
}

$reportedStatus = 'INCOMPLETE'
$reportedValid = $false
# Count every declaration before interpreting it. An unknown or malformed
# second value must not disappear from the ambiguity check.
$statusMatches = [regex]::Matches($content, '(?m)^qualification_status[ \t]*=[ \t]*(?<value>[^\r\n]*)\r?$')
$validMatches = [regex]::Matches($content, '(?m)^qualification_execution_valid[ \t]*=[ \t]*(?<value>[^\r\n]*)\r?$')
if ($statusMatches.Count -eq 1 -and $validMatches.Count -eq 1) {
    $statusValue = $statusMatches[0].Groups['value'].Value
    $validValue = $validMatches[0].Groups['value'].Value
    if ($statusValue -cin @('PASS', '"PASS"') -and $validValue -ceq 'true') {
        $reportedStatus = 'PASS'
        $reportedValid = $true
    }
    elseif ($statusValue -cin @('FAIL', '"FAIL"') -and $validValue -ceq 'false') {
        $reportedStatus = 'FAIL'
    }
}

$sha = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
$lfBytes = $encoding.GetBytes($content.Replace("`r`n", "`n"))
$lfSha = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($lfBytes)).ToLowerInvariant()
$metadata = [ordered]@{
    schema = 'fold-verification-run-log-v1'
    qualification_id = $QualificationId
    invocation_head = $InvocationHead
    historical_source_head = $HistoricalHead
    scientific_training_requested = $false
    log_sha256 = $sha
    log_bytes = $bytes.Length
    normalized_lf_log_sha256 = $lfSha
    normalized_lf_log_bytes = $lfBytes.Length
    reported_status = $reportedStatus
    reported_execution_valid = $reportedValid
    acceptance_status = 'NOT_YET_REVIEWED'
}

$directory = Join-Path $Root $RelativeDirectory
$destination = Join-Path $directory 'latest.log'
$metadataPath = Join-Path $directory 'latest.json'
$cursor = $directory
while ($null -ne $cursor) {
    $existing = Get-Item -LiteralPath $cursor -Force -ErrorAction SilentlyContinue
    if ($null -ne $existing) {
        Require-Condition ($existing -is [IO.DirectoryInfo] -and ($existing.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'Verification publication directory must not contain a link, junction or file'
    }
    if ($cursor -eq $Root) { break }
    $cursor = [IO.Path]::GetDirectoryName($cursor)
}
Require-Condition ($cursor -eq $Root) 'Verification publication must stay within the repository'
$existingLog = Get-Item -LiteralPath $destination -Force -ErrorAction SilentlyContinue
$existingMetadata = Get-Item -LiteralPath $metadataPath -Force -ErrorAction SilentlyContinue
Require-Condition ($null -eq $existingLog -and $null -eq $existingMetadata) 'Existing verification publication must be inspected; do not overwrite or rerun'
New-Item -ItemType Directory -Force -Path $directory | Out-Null
[IO.File]::WriteAllBytes($destination, $bytes)
[IO.File]::WriteAllText($metadataPath, (($metadata | ConvertTo-Json -Depth 4) + "`n"), $encoding)
Require-Condition ((Get-FileHash -LiteralPath $fullLog -Algorithm SHA256).Hash.ToLowerInvariant() -eq $sha) 'Source log changed while publishing'

$allowed = @(($RelativeDirectory + '/latest.log'), ($RelativeDirectory + '/latest.json'))
git add -- $allowed
Require-Condition ($LASTEXITCODE -eq 0) 'Unable to stage verification log'
$staged = @(git diff --cached --name-only)
Require-Condition ($LASTEXITCODE -eq 0 -and $staged.Count -eq 2 -and @($staged | Where-Object { $_ -notin $allowed }).Count -eq 0) 'Unexpected staged files during verification publication'
$currentHead = git rev-parse HEAD
Require-Condition ($LASTEXITCODE -eq 0 -and $currentHead -eq $InvocationHead) 'HEAD changed while staging verification publication'
git diff --quiet
Require-Condition ($LASTEXITCODE -eq 0) 'Unstaged tracked changes appeared during verification publication'
git commit -m 'logs(fold): publish C350 verification baseline attempt [skip ci]'
Require-Condition ($LASTEXITCODE -eq 0) 'Unable to commit verification log; retain existing evidence'
$logCommit = git rev-parse HEAD
Require-Condition ($LASTEXITCODE -eq 0) 'Unable to identify verification publication commit'
git push origin $Branch
if ($LASTEXITCODE -ne 0) { throw "Verification log push failed; local commit retained: $logCommit. Publish this existing commit; do not rerun qualification." }
Write-Output 'qualification_log_publish = PASS'
Write-Output "qualification_log_commit = $logCommit"
Write-Output "qualification_log_path = $($allowed[0])"
Write-Output "qualification_log_sha256 = $sha"
Write-Output "qualification_reported_status = $reportedStatus"
Write-Output 'qualification_acceptance = NOT_YET_REVIEWED'
