. "$PSScriptRoot\portable_env.ps1"
try {
    Assert-PortableLocation
    if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { throw 'Windows x64 required.' }
    $cpu = (Get-CimInstance Win32_ComputerSystem).NumberOfLogicalProcessors
    $ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB,2)
    $drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot($root).Substring(0,1))
    Write-Host "CPU_LOGICAL=$cpu RAM_GiB=$ram FREE_GiB=$([math]::Round($drive.Free/1GB,2))"
    if ($cpu -lt 2 -or $ram -lt 8 -or $drive.Free -lt 4GB) { throw 'Need >=2 logical CPUs, 8 GiB RAM and 4 GiB free for setup/runs.' }
    $manifest = Get-Content "$root\runtime\checksums.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($item in $manifest.PSObject.Properties) {
        $file = Join-Path $root $item.Name
        if (-not (Test-Path -LiteralPath $file) -or (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $item.Value) { throw "Runtime checksum mismatch: $($item.Name)" }
    }
    Write-Host 'RUNTIME_CHECKSUM=PASS'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $site = Join-Path $root 'runtime\python\Lib\site-packages'
    $marker = Join-Path $root 'logs\setup_location.txt'
    New-Item -ItemType Directory -Force $site | Out-Null
    if (-not (Test-Path "$site\pip\__main__.py")) {
        $pipWheel = Get-ChildItem "$root\runtime\wheels\pip-*.whl" | Select-Object -First 1
        [System.IO.Compression.ZipFile]::ExtractToDirectory($pipWheel.FullName,$site)
    }
    # Embeddable Python is application-local; no venv, registry or system installer.
    Invoke-Python @('-m','pip','install','--no-index','--no-cache-dir','--find-links',"$root\runtime\wheels",'-r',"$root\requirements-lock.txt")
    Invoke-Python @('-m','pip','check')
    Invoke-Python @("$PSScriptRoot\portable_smoke.py",'--master','local[2]')
    Set-Content -LiteralPath $marker -Value $root -Encoding UTF8
    Write-Host 'SETUP_RESULT=PASS'
} catch { Write-Host "SETUP_RESULT=FAIL: $_"; exit 1 }
