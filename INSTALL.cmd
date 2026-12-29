@echo off
rem Sets up the video editor on this PC: Blender, FFmpeg, Python and Claude Code.
rem Double-click it, or type  C:\ClaudeMove\INSTALL.cmd  in PowerShell. Start it again at any time: it goes on where it stopped.
rem What it does, step by step: EDITOR-SETUP.md.
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "UV_INSTALL_DIR=%USERPROFILE%\.local\bin"
set "UVEXE=%UV_INSTALL_DIR%\uv.exe"
if exist "%UVEXE%" goto run
echo Getting uv, the program that brings Python ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/0.13.1/install.ps1 | iex"
if exist "%UVEXE%" goto run
echo.
echo uv could not be installed. Check the internet, then start INSTALL.cmd again.
pause
exit /b 1
:run
"%UVEXE%" run --no-project --python 3.13 setup\install.py %*
if "%~1"=="" pause
