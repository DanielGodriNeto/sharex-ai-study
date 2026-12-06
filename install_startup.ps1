$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$targetScript = Join-Path $scriptDir "study_hotkey.py"
$pythonw = (Get-Command pythonw).Source
$startupDir = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startupDir "ShareX-AI-Study.lnk"

$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut($shortcutPath)
$sc.TargetPath = $pythonw
$sc.Arguments = "`"$targetScript`""
$sc.WorkingDirectory = $scriptDir
$sc.Description = "AI Study Overlay (Ctrl+Shift+Q)"
$sc.Save()

Write-Output "Startup configurado: $shortcutPath"
