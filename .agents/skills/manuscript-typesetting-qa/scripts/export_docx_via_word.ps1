<#
.SYNOPSIS
    Render a .docx file to PDF using genuine Microsoft Word (WINWORD.EXE) COM automation.
.DESCRIPTION
    Updates fields, repaginates with Word's native typesetting engine, reports exact
    page and word counts, exports PDF via ExportAsFixedFormat, and releases COM cleanly.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$InputDocx,

    [Parameter(Mandatory = $true)]
    [string]$OutputPdf
)

$ErrorActionPreference = "Stop"

$fullIn = [System.IO.Path]::GetFullPath($InputDocx)
$fullOut = [System.IO.Path]::GetFullPath($OutputPdf)

if (-not (Test-Path -LiteralPath $fullIn)) {
    Write-Error "Input DOCX not found: $fullIn"
    exit 1
}

$outDir = Split-Path -Parent $fullOut
if (-not [string]::IsNullOrEmpty($outDir) -and -not (Test-Path -LiteralPath $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}

$beforeWordPids = @(Get-Process -Name WINWORD -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
$word = $null
$doc = $null
$exitCode = 0

try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0  # wdAlertsNone

    # Open(FileName, ConfirmConversions, ReadOnly, AddToRecentFiles)
    $doc = $word.Documents.Open($fullIn, $false, $true, $false)

    $doc.Repaginate()
    $fields = $doc.Fields
    [void]$fields.Update()
    [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($fields)
    $fields = $null

    # Update fields in headers, footers, footnotes, and other story ranges
    $storyRanges = $doc.StoryRanges
    foreach ($storyRange in $storyRanges) {
        $curr = $storyRange
        while ($null -ne $curr) {
            $currFields = $curr.Fields
            if ($currFields.Count -gt 0) {
                [void]$currFields.Update()
            }
            [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($currFields)
            $next = $curr.NextStoryRange
            [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($curr)
            $curr = $next
        }
    }
    [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($storyRanges)
    $storyRanges = $null

    $doc.Repaginate()
    $pageCount = $doc.ComputeStatistics(2)  # wdStatisticPages
    $wordCount = $doc.ComputeStatistics(0)  # wdStatisticWords

    # ExportAsFixedFormat(OutputFileName, ExportFormat=17[PDF], OpenAfterExport, OptimizeFor=0[Print],
    #   Range=0[All], From, To, Item=0[DocumentContent], IncludeDocProps, KeepIRM,
    #   CreateBookmarks=1[Headings], DocStructureTags, BitmapMissingFonts, UseISO19005_1)
    $doc.ExportAsFixedFormat(
        $fullOut,
        17,
        $false,
        0,
        0,
        1,
        1,
        0,
        $true,
        $true,
        1,
        $true,
        $true,
        $false
    )

    if (-not (Test-Path -LiteralPath $fullOut)) {
        throw "Word completed ExportAsFixedFormat, but PDF was not created at: $fullOut"
    }

    $pdfSize = (Get-Item -LiteralPath $fullOut).Length
    Write-Output "WORD_EXPORT_OK"
    Write-Output "  Input : $fullIn"
    Write-Output "  Output: $fullOut ($pdfSize bytes)"
    Write-Output "  Pages : $pageCount"
    Write-Output "  Words : $wordCount"
}
catch {
    Write-Error "Word COM PDF export failed: $_"
    $exitCode = 1
}
finally {
    if ($null -ne $doc) {
        try {
            $saveChanges = [ref]0  # wdDoNotSaveChanges = 0
            $doc.Close($saveChanges)
        }
        catch {
            Write-Warning "doc.Close warning: $_"
        }
        try { [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($doc) } catch { }
        $doc = $null
    }
    if ($null -ne $word) {
        try {
            $word.Quit([ref]0)  # wdDoNotSaveChanges = 0
        }
        catch {
            try { $word.Quit() } catch { Write-Warning "word.Quit warning: $_" }
        }
        try { [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($word) } catch { }
        $word = $null
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()

    # Wait briefly for Word (and any COM add-ins) to finish shutting down; if our own
    # newly spawned '/Automation -Embedding' instance remains stuck, terminate only that PID.
    $deadline = (Get-Date).AddSeconds(5)
    do {
        $newPids = @(Get-Process -Name WINWORD -ErrorAction SilentlyContinue |
            Where-Object { $beforeWordPids -notcontains $_.Id } |
            Select-Object -ExpandProperty Id)
        if ($newPids.Count -eq 0) { break }
        Start-Sleep -Milliseconds 250
    } while ((Get-Date) -lt $deadline)

    foreach ($orphanPid in $newPids) {
        $procInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $orphanPid" -ErrorAction SilentlyContinue
        if ($null -ne $procInfo -and $procInfo.CommandLine -match "/Automation" -and $procInfo.CommandLine -match "-Embedding") {
            Stop-Process -Id $orphanPid -Force -ErrorAction SilentlyContinue
        }
    }
}

exit $exitCode
