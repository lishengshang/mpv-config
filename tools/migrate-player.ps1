# Read data from an older player. Each group must be selected or confirmed.
if (!$From) {
    if ($MigrationSelection) { throw 'Specify the old player folder with -From.' }
    $From = (Read-Host 'Folder of the old player containing mpv.exe').Trim('"')
}
$old = (Resolve-Path -LiteralPath $From).Path.TrimEnd('\')
if ($old -ieq $player -or $old.StartsWith($player + '\', [StringComparison]::OrdinalIgnoreCase) -or
    $player.StartsWith($old + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use two separate player directories.'
}
Assert-LocalPath $old
$oldConfig = Join-Path $old 'portable_config'
Assert-LocalPath $oldConfig
if (!(Test-Path -LiteralPath (Join-Path $old 'mpv.exe') -PathType Leaf) -or
    !(Test-Path -LiteralPath $oldConfig -PathType Container)) {
    throw 'The old directory needs mpv.exe and portable_config.'
}

function Confirm-Migration([string]$Prompt) {
    return (Read-Host "$Prompt [y/N]") -ieq 'y'
}

function Copy-UserFiles([string]$Source, [string]$Target, [switch]$Subtitles, [switch]$PersonalFiles) {
    if (!(Test-Path -LiteralPath $Source -PathType Container)) { return }
    Assert-LocalPath $Source
    Assert-LocalPath $Target
    foreach ($file in Get-ChildItem -LiteralPath $Source -File -Force -Recurse) {
        if ($file.Name -eq 'mpv.log') { continue }
        $relative = $file.FullName.Substring($Source.Length + 1)
        if ($PersonalFiles -and $relative.StartsWith('subtitles\', [StringComparison]::OrdinalIgnoreCase)) {
            # Old Base kept generated and user-added subtitles together. They can
            # still be opened manually when cache identities no longer match.
            $destination = Join-Path $config ('cache\ai-subtitles\' + $relative.Substring('subtitles\'.Length))
        } elseif ($PersonalFiles -and $relative.StartsWith('screenshots\', [StringComparison]::OrdinalIgnoreCase)) {
            $destination = Join-Path $config ('files\screen\' + $relative.Substring('screenshots\'.Length))
        } else {
            $destination = Join-Path $Target $relative
        }
        if ($Subtitles -and ($relative -match '(^|\\)work-[^\\]+\\' -or
            ($file.Extension -notin '.srt','.ass','.vtt' -and $file.Name -ne 'complete.json' -and $file.Name -notlike '*.srt.complete'))) {
            continue
        }
        Assert-LocalPath $file.FullName
        Assert-LocalPath $destination
        if (Test-Path -LiteralPath $destination) { continue }
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
        [IO.File]::Copy($file.FullName, $destination)
    }
}

$catalog = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'first-setup-sources.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$runtimePath = Join-Path $old "components\$($catalog.whisper.directory)\faster-whisper-xxl.exe"
$foundWhisper = Test-Path -LiteralPath $runtimePath -PathType Leaf
$foundRtx = (Test-Path -LiteralPath (Join-Path $old 'VSScript.dll') -PathType Leaf) -or
    (Test-Path -LiteralPath (Join-Path $oldConfig 'state\components\vs.json') -PathType Leaf)
$foundQwen = @(Get-ChildItem -LiteralPath (Join-Path $old 'components') -Directory -Filter 'qwen*' -ErrorAction SilentlyContinue).Count -gt 0
$foundSenseVoice = @(Get-ChildItem -LiteralPath (Join-Path $old 'components') -Directory -Filter 'sensevoice*' -ErrorAction SilentlyContinue).Count -gt 0
$oldLocal = Join-Path $oldConfig 'local.conf'
$foundLocal = Test-Path -LiteralPath $oldLocal -PathType Leaf
$progress = @('cache\watch_later', 'state\watch_later') | ForEach-Object { Join-Path $oldConfig $_ }
$oldFiles = Join-Path $oldConfig 'files'
$oldSubtitles = Join-Path $oldConfig 'cache\ai-subtitles'
$foundProgress = @(Get-ChildItem -LiteralPath $progress -File -ErrorAction SilentlyContinue).Count -gt 0
$foundSubtitles = @(Get-ChildItem -LiteralPath $oldSubtitles -ErrorAction SilentlyContinue | Select-Object -First 1).Count -gt 0
$foundFiles = @(Get-ChildItem -LiteralPath $oldFiles -Force -ErrorAction SilentlyContinue | Select-Object -First 1).Count -gt 0
Write-Host "Detected in $old"
Write-Host "  Whisper: $foundWhisper; RTX: $foundRtx"
Write-Host "  Qwen: $foundQwen; SenseVoice: $foundSenseVoice"
Write-Host "  Playback progress: $foundProgress; Subtitle cache: $foundSubtitles; Personal files: $foundFiles"
Write-Host "  Private config: $foundLocal"
$copyData = ($foundProgress -or $foundSubtitles -or $foundFiles) -and
    ($MigrationSelection -in 'PersonalFiles','All' -or
        (!$MigrationSelection -and (Confirm-Migration 'Copy playback progress, subtitles and personal files')))
$copyLocal = $foundLocal -and ($MigrationSelection -in 'PrivateConfig','All' -or
    (!$MigrationSelection -and (Confirm-Migration 'Save a private copy of old local.conf for review')))
if ($copyData) {
    foreach ($directory in $progress) { Copy-UserFiles $directory (Join-Path $config 'cache\watch_later') }
    Copy-UserFiles $oldSubtitles (Join-Path $config 'cache\ai-subtitles') -Subtitles
    Copy-UserFiles $oldFiles (Join-Path $config 'files') -PersonalFiles
}
if ($copyLocal) {
    Assert-LocalPath $oldLocal
    $saved = Join-Path $config 'state\local-before-migration.conf'
    Assert-LocalPath $saved
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($saved)) | Out-Null
    if (Test-Path -LiteralPath $saved) {
        Write-Host 'Kept the existing private settings copy in state\local-before-migration.conf.'
    } else {
        [IO.File]::Copy($oldLocal, $saved)
        Write-Host 'Private settings saved for review in state\local-before-migration.conf.'
    }
}
if ($MigrationSelection -and !$copyData -and !$copyLocal) {
    Write-Host 'No files from the selected groups were found in the old player.'
}
if ($foundWhisper -or $foundRtx -or $foundQwen -or $foundSenseVoice) {
    Write-Host 'To install a dependency, choose it in first-setup.cmd. To reuse verified downloads, run:'
    Write-Host ('  first-setup.cmd -From "' + $old + '"')
}
Write-Host 'Migration finished. Start the new player with start-mpv.cmd.'
