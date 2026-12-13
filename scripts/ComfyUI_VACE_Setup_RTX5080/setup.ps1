$ErrorActionPreference = 'Stop'
$Comfy = Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI'
$Python = Join-Path $Comfy '.venv\Scripts\python.exe'
$Project = Join-Path $env:USERPROFILE 'OneDrive\Desktop\Notas\Project\video_ai'
if (!(Test-Path -LiteralPath $Python)) { throw "ComfyUI Python not found: $Python" }
& $Python (Join-Path $PSScriptRoot 'setup_vace.py') --comfy $Comfy --project $Project
if ($LASTEXITCODE -ne 0) { throw "Setup stopped with exit code $LASTEXITCODE. See the error above." }
