param(
    [Parameter(Mandatory=$true)][string]$LogTimestampUtc,
    [int]$RuntimePid = 0
)

# Operational evidence reader only. Dot-source with LogTimestampUtc to test functions.
function ConvertTo-C347EventRecord {
    param([Parameter(Mandatory=$true)]$Record, [int]$RuntimePid = 0)
    $values = @{}; $parseError = $null; $fallback = $null; $truncated = $false
    try {
        $rawXml = $Record.ToXml()
        if ($rawXml.Length -gt 131072) { throw 'Event XML exceeds 128 KiB' }
        [xml]$document = $rawXml
        foreach ($item in $document.SelectNodes('/*[local-name()="Event"]/*[local-name()="EventData"]/*[local-name()="Data"]')) {
            $name = $item.GetAttribute('Name')
            if ($name) { $values[$name] = $item.InnerText }
        }
    } catch { $parseError = $_.Exception.GetType().FullName }

    $application = if ($values.ContainsKey('AppName')) { $values['AppName'] } else { $values['P1'] }
    if (-not $application -and $values.ContainsKey('AppPath')) { $application = $values['AppPath'] }
    $pythonName = '(?i)^pythonw?(?:\d+(?:\.\d+)*)?\.exe$'
    if ($application) {
        if (($application -split '[\\/]')[-1] -notmatch $pythonName) {
            return [pscustomobject]@{ kind='SKIPPED'; event=$null; parse_error=$parseError }
        }
    } else {
        # A missing/unreadable schema must not silently become "no events".
        $messageProperty = $Record.PSObject.Properties['Message']
        $message = if ($null -ne $messageProperty) { [string]$messageProperty.Value } else { '' }
        if (-not $message) {
            return [pscustomobject]@{ kind='UNREADABLE'; event=$null; parse_error='MissingApplicationAndMessage' }
        }
        if ($message -notmatch '(?i)\bpythonw?(?:\d+(?:\.\d+)*)?\.exe\b') {
            return [pscustomobject]@{ kind='SKIPPED'; event=$null; parse_error=$parseError }
        }
        if ($message.Length -gt 4096) { $message = $message.Substring(0,4096); $truncated = $true }
        $fallback = $message
    }

    $fields = [ordered]@{}
    $allowed = @('AppName','AppVersion','AppPath','ModuleName','ModuleVersion','ModulePath',
        'ExceptionCode','FaultingOffset','ProcessId','IntegratorReportId','ReportId',
        'EventName','P1','P2','P4','P5','P7','P8')
    foreach ($name in $allowed) {
        if ($values.ContainsKey($name)) {
            $value = [string]$values[$name]
            if ($value.Length -gt 4096) { $value = $value.Substring(0,4096); $truncated = $true }
            $fields[$name] = $value
        }
    }
    $faultingProcess = $null
    if ($values.ContainsKey('ProcessId')) {
        try {
            $rawProcess = [string]$values['ProcessId']
            $faultingProcess = if ($rawProcess -match '^0x') {
                [Convert]::ToUInt32($rawProcess.Substring(2),16)
            } else { [Convert]::ToUInt32($rawProcess,10) }
        } catch { $faultingProcess = $null }
    }
    $relation = if ($RuntimePid -le 0 -or $null -eq $faultingProcess) { 'UNAVAILABLE' }
        elseif ($RuntimePid -eq $faultingProcess) { 'MATCH' } else { 'DIFFERENT_PID' }
    $event = [ordered]@{
        time_created_utc = ([datetime]$Record.TimeCreated).ToUniversalTime().ToString('o')
        id = [int]$Record.Id; provider = [string]$Record.ProviderName
        record_id = [long]$Record.RecordId; fields = $fields
        faulting_process_id = $faultingProcess; runtime_pid_relation = $relation
        parsing = $(if ($null -ne $fallback) { 'MESSAGE_FALLBACK' } else { 'XML_FIELDS' })
        fields_truncated = $truncated; message_fallback = $fallback
    }
    return [pscustomobject]@{ kind='MATCH'; event=$event; parse_error=$parseError }
}

function Get-C347WindowsEventReport {
    param([Parameter(Mandatory=$true)][string]$LogTimestampUtc, [int]$RuntimePid=0,
        [bool]$WindowsHost=$IsWindows)
    $report = [ordered]@{
        schema='fold-c347-windows-events-v1'; status='QUERY_FAILED'
        window_start_utc=$null; window_end_utc=$null; timewindow=$null; runtime_pid=$RuntimePid
        query_limit=200; queried_events=0; query_truncated=$false
        parse_failures=0; events=@(); error=$null
    }
    try {
        if ($PSVersionTable.PSVersion -lt [version]'7.3') { throw 'PowerShell 7.3 or later is required' }
        if ($RuntimePid -lt 0) { throw 'RuntimePid must be nonnegative' }
        if ($LogTimestampUtc -notmatch '(?:Z|[+-]\d{2}:\d{2})$') { throw 'Timestamp requires an explicit UTC offset' }
        $stamp = [DateTimeOffset]::Parse($LogTimestampUtc,[Globalization.CultureInfo]::InvariantCulture)
        $start = $stamp.UtcDateTime.AddMinutes(-10); $end = $stamp.UtcDateTime.AddMinutes(10)
        $report.window_start_utc = $start.ToString('o'); $report.window_end_utc = $end.ToString('o')
        $report.timewindow = @{ start_utc=$report.window_start_utc; end_utc=$report.window_end_utc }
        if (-not $WindowsHost) { $report.status='NOT_WINDOWS'; return $report }
        try {
            $records = @(Get-WinEvent -FilterHashtable @{
                LogName='Application'; Id=1000,1001
                ProviderName='Application Error','Windows Error Reporting'
                StartTime=$start; EndTime=$end
            } -MaxEvents 201 -ErrorAction Stop)
        } catch {
            if ($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*') {
                $report.status='NO_MATCHING_EVENTS'; return $report
            }
            throw
        }
        $report.queried_events = $records.Count
        $report.query_truncated = $records.Count -gt 200
        $retained = [Collections.Generic.List[object]]::new()
        $fieldTruncation = $false
        foreach ($record in ($records | Select-Object -First 200)) {
            if (-not (($record.Id -eq 1000 -and $record.ProviderName -eq 'Application Error') -or
                ($record.Id -eq 1001 -and $record.ProviderName -eq 'Windows Error Reporting'))) { continue }
            try {
                $converted = ConvertTo-C347EventRecord -Record $record -RuntimePid $RuntimePid
                if ($converted.parse_error) { $report.parse_failures++ }
                if ($converted.kind -eq 'MATCH') {
                    $retained.Add($converted.event)
                    $fieldTruncation = $fieldTruncation -or $converted.event.fields_truncated
                }
            } catch { $report.parse_failures++ }
        }
        $report.events = @($retained.ToArray())
        $report.status = if ($report.query_truncated -or $fieldTruncation) { 'TRUNCATED' }
            elseif ($report.parse_failures -gt 0) { 'QUERY_FAILED' }
            elseif ($retained.Count -gt 0) { 'OK' } else { 'NO_MATCHING_EVENTS' }
        if ($report.parse_failures -gt 0) { $report.error = @{ type='EventParseFailure'; count=$report.parse_failures } }
    } catch {
        $message = $_.Exception.Message
        $report.status = 'QUERY_FAILED'
        $report.error = @{
            type=$_.Exception.GetType().FullName; id=$_.FullyQualifiedErrorId
            message=$message.Substring(0,[Math]::Min(512,$message.Length))
            message_truncated=($message.Length -gt 512)
        }
    }
    return $report
}

if ($MyInvocation.InvocationName -ne '.') {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    Get-C347WindowsEventReport -LogTimestampUtc $LogTimestampUtc -RuntimePid $RuntimePid |
        ConvertTo-Json -Depth 8 -Compress
}
