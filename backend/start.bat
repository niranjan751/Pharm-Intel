@echo off
REM Start Pharmacy Intelligence Backend (visible console window)
cd /d "%~dp0"
call .venv\Scripts\activate
python run.py
