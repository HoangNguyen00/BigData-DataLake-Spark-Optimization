param([switch]$AllowIncompleteScreenshots)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$images = @(Get-ChildItem -LiteralPath "$root\screenshots" -File | Where-Object { $_.Name -match '^Hinh_\d+_.*\.png$' })
$missing = @(1..24 | Where-Object { $n = $_; -not ($images | Where-Object { $_.Name -match "^Hinh_${n}_" }) })
if ($missing.Count -gt 0 -and -not $AllowIncompleteScreenshots) { throw "Missing screenshots: $($missing -join ', '). Capture/add images first, or explicitly use -AllowIncompleteScreenshots for an incomplete draft." }
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipPath = Join-Path $root 'DataLake_Spark_Report_Materials.zip'
$files = @()
foreach ($folder in @('src','scripts','docs','results','screenshots')) {
    $files += Get-ChildItem -LiteralPath (Join-Path $root $folder) -File -Recurse | Where-Object {
        $_.Extension -in @('.py','.ps1','.md','.json','.csv','.txt','.png') -and $_.FullName -notmatch '[\\/](__pycache__|_parquet_smoke)[\\/]'
    }
}
$files += Get-Item -LiteralPath "$root\README.md","$root\requirements.txt"
$files += Get-ChildItem -LiteralPath "$root\logs" -File | Where-Object { $_.Extension -in @('.log','.json') }
$files += Get-ChildItem -LiteralPath "$root\logs\events04" -File | Where-Object { $_.Name -notlike '*.inprogress' }
$zip = [System.IO.Compression.ZipFile]::Open($zipPath,[System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($file in $files) {
        $relative = $file.FullName.Substring($root.Length+1).Replace('\','/')
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$file.FullName,$relative) | Out-Null
    }
} finally { $zip.Dispose() }
Write-Host "EXPORTED=$zipPath; Missing screenshot numbers: $($missing -join ', ')"
