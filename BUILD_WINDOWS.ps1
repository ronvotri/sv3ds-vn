$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Path 'work/windows-builder/Support/metadata' -Force | Out-Null
python -m venv work/build-env
if ($LASTEXITCODE -ne 0) { throw 'Cannot create Python build environment' }
$buildPython = Join-Path $PSScriptRoot 'work/build-env/Scripts/python.exe'
& $buildPython -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw 'Cannot install build dependencies' }
dotnet publish tools/ContentBridge/ContentBridge.csproj -c Release --nologo -o work/windows-builder/Support/bridge
if ($LASTEXITCODE -ne 0) { throw 'Cannot build ContentBridge' }
Copy-Item -Path metadata/*.json -Destination work/windows-builder/Support/metadata
& $buildPython -m PyInstaller --onefile --windowed --noconfirm --name TAO_GAME_VIET_HOA --paths tools --exclude-module numpy --exclude-module psutil --exclude-module charset_normalizer --exclude-module defusedxml --distpath work/windows-builder --workpath work/pyinstaller-temp --specpath work tools/windows_builder.py
if ($LASTEXITCODE -ne 0) { throw 'Cannot build Windows EXE' }
& $buildPython tools/package_windows_builder.py
if ($LASTEXITCODE -ne 0) { throw 'Cannot package tools' }
Write-Host 'Done. See DELIVERY. No game or translation pack is needed to build the tools.'
