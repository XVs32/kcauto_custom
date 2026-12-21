@echo off

setlocal enabledelayedexpansion



set "VENV_PATH=..\..\.venv"

set "BIN_PATH=..\..\bin"

set "ROOT_PATH=..\..\"



:: 啟動虛擬環境

if not exist "%VENV_PATH%\Scripts\activate.bat" (

    echo Error: %VENV_PATH%\Scripts\activate.bat not found

    exit /b 1

)

call "%VENV_PATH%\Scripts\activate.bat"



:: 清空 bin 資料夾，避免舊版本的輸出被一併打包

if exist "%BIN_PATH%" rmdir /s /q "%BIN_PATH%"

if exist "%ROOT_PATH%kcauto_cui.exe" del /f /q "%ROOT_PATH%kcauto_cui.exe"



:: ---------------------------------------------------------

:: 1. 編譯核心 GUI 程式 (放在 bin 資料夾)

:: ---------------------------------------------------------

set "src_custom=..\..\kcauto\__main__.py"



echo Building Core: kcauto_custom...

python -m PyInstaller -D --clean %src_custom% -p ..\..\kcauto\ --distpath %BIN_PATH% --name "kcauto_custom"

if errorlevel 1 (

    echo Error: PyInstaller failed for kcauto_custom

    call "%VENV_PATH%\Scripts\deactivate.bat"

    exit /b 1

)



:: ---------------------------------------------------------

:: 2. 編譯 CUI 啟動器 (放在根目錄，指向 bin 內的執行檔)

:: ---------------------------------------------------------

set "src_cui=..\..\kcauto\kcauto_cui.py"

set "icon_path=..\..\assets\cui\bot.ico"

echo Building Launcher: kcauto_cui with icon...
:: 加入 --icon "%icon_path%"
python -m PyInstaller -F --clean --icon "%icon_path%" %src_cui% -p ..\..\kcauto\ --distpath %ROOT_PATH% --name "kcauto_cui" ^
    --add-data "..\..\kcauto\cui\theme.tcss;cui" ^
    --add-data "..\..\kcauto\cui\locales;cui\locales" ^
    --collect-all textual

if errorlevel 1 (

    echo Error: PyInstaller failed for kcauto_cui

    call "%VENV_PATH%\Scripts\deactivate.bat"

    exit /b 1

)


:: ---------------------------------------------------------

:: 3. 清理臨時檔案

:: ---------------------------------------------------------

echo Cleaning up temporary files...

rmdir /s /q ".\dist"

rmdir /s /q ".\build"

del .\kcauto_custom.spec

del .\kcauto_cui.spec



:: 停用虛擬環境

call "%VENV_PATH%\Scripts\deactivate.bat"



echo.

echo ======================================================

echo Build Complete!

echo Root Directory:

echo  - kcauto_cui.exe    (Launcher/Console)

echo ======================================================

exit /b 0