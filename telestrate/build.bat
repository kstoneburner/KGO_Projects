@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "VENV_PY=.venv\Scripts\python.exe"
set "VENV_PIP=.venv\Scripts\pip.exe"

if not exist "%VENV_PY%" (
  echo Create the virtual environment first: python -m venv .venv
  exit /b 1
)

echo Installing build dependencies...
"%VENV_PIP%" install -q pyinstaller
if errorlevel 1 exit /b 1

echo Cleaning previous build outputs...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist telestrate.zip del /f /q telestrate.zip

echo Running PyInstaller...
"%VENV_PY%" -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --name telestrate ^
  --onedir ^
  --console ^
  --add-data "static;static" ^
  --hidden-import app ^
  --hidden-import rosstalk ^
  --hidden-import telestrate_session ^
  --hidden-import video_program ^
  --hidden-import uvicorn.logging ^
  --hidden-import uvicorn.loops ^
  --hidden-import uvicorn.loops.auto ^
  --hidden-import uvicorn.protocols ^
  --hidden-import uvicorn.protocols.http ^
  --hidden-import uvicorn.protocols.http.auto ^
  --hidden-import uvicorn.protocols.websockets ^
  --hidden-import uvicorn.protocols.websockets.auto ^
  --hidden-import uvicorn.lifespan.on ^
  --hidden-import uvicorn.lifespan.off ^
  --collect-submodules uvicorn ^
  --collect-submodules fastapi ^
  --collect-submodules starlette ^
  --collect-submodules pydantic ^
  --collect-submodules multipart ^
  run_telestrate.py

if errorlevel 1 (
  echo PyInstaller failed.
  exit /b 1
)

if not exist "dist\telestrate\telestrate.exe" (
  echo Expected dist\telestrate\telestrate.exe was not created.
  exit /b 1
)

echo Creating telestrate.zip...
powershell -NoProfile -Command "Compress-Archive -Path 'dist\telestrate\*' -DestinationPath 'telestrate.zip' -Force"
if errorlevel 1 (
  echo Failed to create telestrate.zip
  exit /b 1
)

echo.
echo Done.
echo   Folder: dist\telestrate\
echo   Zip:    telestrate.zip
echo.
echo End users: unzip telestrate.zip, run telestrate.exe
echo   Client:  http://127.0.0.1:8000/
echo   Display: http://127.0.0.1:8000/display
endlocal
