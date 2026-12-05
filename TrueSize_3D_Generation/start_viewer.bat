@echo off
REM Starts a local web server for the TrueSize Viewer and opens it in your browser.
cd /d "%~dp0"
start "" http://127.0.0.1:8000/viewer/
python -m http.server 8000 --bind 127.0.0.1
