# Builds dist\TakeOne-windows.zip. Run start.bat once first so the models and face tracking files are present.
# For the smallest download, put an int8 CTranslate2 conversion of whisper-base.en in models\whisper-base.en.
param([string]$Python = ".venv\Scripts\python.exe", [string]$Model = "models\whisper-base.en")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$version = (Get-Content VERSION -Raw).Trim()
# The page as the desktop serves it: without the phone engine (static\vendor\engine) or test files.
$web = "build\static"
Remove-Item -Recurse -Force $web -ErrorAction Ignore
robocopy static $web /E /XD "$PSScriptRoot\static\vendor\engine" "$PSScriptRoot\static\_t" /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "Copying static failed" }
& $Python -m PyInstaller --noconfirm --clean --log-level ERROR --onedir --console --name TakeOne --contents-directory app --specpath build `
  --collect-all ctranslate2 --collect-data faster_whisper --hidden-import claude_tool `
  --exclude-module av --exclude-module huggingface_hub --exclude-module tkinter --exclude-module matplotlib --exclude-module PIL `
  --add-data "$PSScriptRoot/$web;static" --add-data "$((Resolve-Path $Model).Path);models/whisper-base.en" server.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
$out = "dist\TakeOne"
Copy-Item README.md, LICENSE, THIRD_PARTY.md, PRIVACY.md, VERSION $out
New-Item -ItemType Directory -Force "$out\.claude\skills" | Out-Null
Copy-Item -Recurse ".claude/skills/take-one-review" "$out/.claude/skills/"
Remove-Item dist\TakeOne-windows.zip -ErrorAction Ignore
Compress-Archive -Path $out -DestinationPath dist\TakeOne-windows.zip -CompressionLevel Optimal
"Take One {0}: {1:N0} MB" -f $version, ((Get-Item dist\TakeOne-windows.zip).Length / 1MB)
