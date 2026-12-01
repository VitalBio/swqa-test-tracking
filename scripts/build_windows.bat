@echo off
REM Build "Quest Log.exe" into dist\Quest Log\ (needs Python 3 on this PC)
cd /d "%~dp0\.."
if not exist .venv python -m venv .venv
.venv\Scripts\pip install -q -r requirements.txt pyinstaller
.venv\Scripts\pyinstaller --noconfirm --clean --windowed --name "Quest Log" --add-data "%CD%\CHANGELOG.md;." --specpath build src\test_tracker.py
echo Built dist\Quest Log\Quest Log.exe
