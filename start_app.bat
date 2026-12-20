@echo off
title Silivri Land Valuation
cd /d "%~dp0"
echo Starting Silivri Land Valuation ...
echo The app opens in your browser. Close this window to stop it.
".venv\Scripts\python.exe" -m streamlit run app\app.py
pause
