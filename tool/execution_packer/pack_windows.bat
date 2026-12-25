@echo off

:: Script #3: Execution pack script for Windows
:: Builds the executables, removes development-only files/folders,
:: and archives the entire folder as kcauto_custom_windows.zip.
::
:: Usage: run from anywhere - paths are derived from the script's location
::   tool\execution_packer\pack_windows.bat

setlocal enabledelayedexpansion

:: Derive paths from the script's own location (%~dp0) so the script
:: works correctly regardless of the current working directory.
set "TOOL_DIR=%~dp0"
if "%TOOL_DIR:~-1%"=="\" set "TOOL_DIR=%TOOL_DIR:~0,-1%"
for %%I in ("%TOOL_DIR%\..\..\") do set "ROOT_DIR=%%~fI"
if "%ROOT_DIR:~-1%"=="\" set "ROOT_DIR=%ROOT_DIR:~0,-1%"

echo ======================================================
echo Execution Pack Script - Windows
echo Tool Dir : %TOOL_DIR%
echo Root Dir : %ROOT_DIR%
echo ======================================================

:: ---------------------------------------------------------
:: Step 1: Build executables via exe_packer.bat
:: ---------------------------------------------------------
echo.
echo [Step 1] Building executables...
cd /d "%TOOL_DIR%"
if not exist "exe_packer.bat" (
    echo Error: exe_packer.bat not found in %TOOL_DIR%
    exit /b 1
)
call exe_packer.bat
if errorlevel 1 (
    echo Error: exe_packer.bat failed
    exit /b 1
)

:: ---------------------------------------------------------
:: Step 2: Remove development-only files and folders
:: ---------------------------------------------------------
echo.
echo [Step 2] Removing unnecessary files and folders...
cd /d "%ROOT_DIR%"

:: The version must be read before kcauto\ is removed
set "VERSION="
for /f "delims=" %%V in ('python tool\execution_packer\make_manifest.py version') do set "VERSION=%%V"
if not defined VERSION (
    echo Error: cannot read the version from kcauto\version.py
    exit /b 1
)

if exist ".git"              rmdir /s /q ".git"
if exist ".github"           rmdir /s /q ".github"
if exist ".githooks"         rmdir /s /q ".githooks"
if exist ".claude"           rmdir /s /q ".claude"
if exist ".venv"             rmdir /s /q ".venv"
if exist "crash_screenshots" rmdir /s /q "crash_screenshots"
if exist "kcauto"            rmdir /s /q "kcauto"
if exist "reference"         rmdir /s /q "reference"
if exist "tests"             rmdir /s /q "tests"
if exist "wiki"              rmdir /s /q "wiki"
if exist ".gitignore"        del /f /q ".gitignore"
if exist ".gitattributes"    del /f /q ".gitattributes"
if exist "AGENTS.md"         del /f /q "AGENTS.md"
if exist "CLAUDE.md"         del /f /q "CLAUDE.md"

:: Keep only tool\execution_packer: this script is still running from there, and
:: cmd.exe re-reads a batch file while running it. The other tools are developer-only.
for /d %%D in ("tool\*") do if /i not "%%~nxD"=="execution_packer" rmdir /s /q "%%D"
for %%F in ("tool\*") do del /f /q "%%F"

:: ---------------------------------------------------------
:: Step 3: Create zip archive of the whole folder
:: ---------------------------------------------------------
echo.
echo [Step 3] Creating zip archive...
:: The updater compares the user's files with this list
python tool\execution_packer\make_manifest.py write "%VERSION%"
if errorlevel 1 (
    echo Error: Failed to write release_manifest.json
    exit /b 1
)
for %%I in ("%ROOT_DIR%") do set "FOLDER_NAME=%%~nxI"
for %%I in ("%ROOT_DIR%\..") do set "PARENT_DIR=%%~fI"
cd /d "%PARENT_DIR%"
powershell -NoProfile -Command "Compress-Archive -Path '%FOLDER_NAME%' -DestinationPath '%FOLDER_NAME%.zip' -Force"
if errorlevel 1 (
    echo Error: Failed to create zip archive
    exit /b 1
)

echo.
echo ======================================================
echo Pack Complete!
echo  - %PARENT_DIR%\%FOLDER_NAME%.zip
echo ======================================================
:: GitHub Actions sets CI=true; do not wait for a key press there
if not defined CI pause
exit /b 0
