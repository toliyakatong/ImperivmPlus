@echo off
setlocal
cd /d "%~dp0source"
python -m PyInstaller --clean --noconfirm --onefile --windowed --icon logo.ico --add-data "logo.ico:." --name ImperivmPlus app.py
if errorlevel 1 exit /b 1
echo Built source\dist\ImperivmPlus.exe

