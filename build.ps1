# Builds dist\TakeOne-windows.zip. Run start.bat once first so the models and face tracking files are present.
# For the smallest download, put an int8 CTranslate2 conversion of whisper-base.en in models\whisper-base.en.
param([string]$Python = ".venv\Scripts\python.exe", [string]$Model = "models\whisper-base.en")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
& $Python -m PyInstaller --noconfirm --clean --log-level ERROR --onedir --console --name TakeOne --contents-directory app --specpath build `
  --collect-all ctranslate2 --collect-data faster_whisper --hidden-import claude_tool `
  --exclude-module av --exclude-module huggingface_hub --exclude-module tkinter --exclude-module matplotlib --exclude-module PIL `
  --add-data "$PSScriptRoot/static;static" --add-data "$((Resolve-Path $Model).Path);models/whisper-base.en" server.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
$out = "dist\TakeOne"
Copy-Item README.md, LICENSE, THIRD_PARTY.md $out
New-Item -ItemType Directory -Force "$out\.claude\skills" | Out-Null
Copy-Item -Recurse ".claude/skills/take-one-review" "$out/.claude/skills/"
Remove-Item dist\TakeOne-windows.zip -ErrorAction Ignore
Compress-Archive -Path $out -DestinationPath dist\TakeOne-windows.zip -CompressionLevel Optimal
"{0:N0} MB" -f ((Get-Item dist\TakeOne-windows.zip).Length / 1MB)
