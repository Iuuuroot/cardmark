@echo off
setlocal
title Build md-flashdrill.exe
cd /d "%~dp0"

echo ============================================
echo  Building md-flashdrill.exe (Windows)
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python was not found. Please install Python 3.9+ from
  echo         https://www.python.org/downloads/ and tick
  echo         "Add python.exe to PATH", then run this file again.
  pause
  exit /b 1
)

echo [1/3] Installing PyInstaller and Pillow (image upload)...
python -m pip install --upgrade pyinstaller pillow
if errorlevel 1 (
  echo [ERROR] Failed to install PyInstaller / Pillow.
  pause
  exit /b 1
)

echo [2/3] Building one-file windowed executable...
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name md-flashdrill ^
  --add-data "sample_deck.md;." ^
  --add-data "examples;examples" ^
  --add-data "fonts;fonts" ^
  flashdrill_app.py
if errorlevel 1 (
  echo [ERROR] PyInstaller build failed.
  pause
  exit /b 1
)

echo [3/3] Verifying output...
if exist "dist\md-flashdrill.exe" (
  echo.
  echo [DONE] Ready at: dist\md-flashdrill.exe
  echo        Double-click it to start - no Python needed on the target PC.
  echo        Progress is stored in %%APPDATA%%\md-flashdrill\stats.json
) else (
  echo [ERROR] dist\md-flashdrill.exe was not created.
  pause
  exit /b 1
)

pause
endlocal
