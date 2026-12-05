$ErrorActionPreference = "Stop"
$base = Join-Path $env:LOCALAPPDATA "OpenJarvis\src"
if (-not (Test-Path (Join-Path $base "pyproject.toml")) -and -not (Test-Path (Join-Path $base "openjarvis"))) {
  Write-Host "OpenJarvis folder was not found at $base" -ForegroundColor Yellow
  Write-Host "Install OpenJarvis first, then run this installer again."
  Read-Host "Press Enter to exit"; exit 1
}
$handler = Join-Path $base "jarvis_protocol_handler.ps1"
$handlerContent = @'
$ErrorActionPreference = "Stop"
$base = Join-Path $env:LOCALAPPDATA "OpenJarvis\src"
Set-Location $base
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit","-Command","Set-Location -LiteralPath '$base'; uv run jarvis chat --voice")
'@
Set-Content -Path $handler -Value $handlerContent -Encoding UTF8
$command = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$handler`" `"%1`""
New-Item -Path "HKCU:\Software\Classes\jarvis" -Force | Out-Null
Set-Item -Path "HKCU:\Software\Classes\jarvis" -Value "URL:MR PERFECT YADAV JARVIS Protocol"
New-ItemProperty -Path "HKCU:\Software\Classes\jarvis" -Name "URL Protocol" -Value "" -PropertyType String -Force | Out-Null
New-Item -Path "HKCU:\Software\Classes\jarvis\shell\open\command" -Force | Out-Null
Set-Item -Path "HKCU:\Software\Classes\jarvis\shell\open\command" -Value $command
Write-Host "JARVIS clap bridge installed. Open the website on this PC and enable clap listening." -ForegroundColor Green
Read-Host "Press Enter to exit"
