@echo off
rem Starts the backend, the web app and the public tunnel.
rem   start.bat        production build (use this for phones and demos)
rem   start.bat dev    development mode (pages reload when code changes)
setlocal
cd /d "%~dp0"

if not exist "api\.venv\Scripts\python.exe" (
  echo First run: setting up Python packages...
  python -m venv api\.venv || goto :fail
  api\.venv\Scripts\python -m pip install -q -r api\requirements.txt || goto :fail
)
if not exist "web\node_modules" (
  echo First run: installing web packages...
  pushd web
  call npm install || goto :fail
  popd
)
if not exist "api\.env" copy "api\.env.example" "api\.env" >nul
rem Keep the shared demo database and add the lamp once on existing installs.
set "seed_args=--if-missing"
if exist "api\data\truesize.db" set "seed_args=--if-missing --only desk_lamp"
pushd api
.venv\Scripts\python -m seed.seed %seed_args% || goto :fail
popd

start "TrueSize backend" cmd /k "cd /d "%~dp0api" && .venv\Scripts\python -m uvicorn app.main:app --port 8000"
if /i "%~1"=="dev" (
  start "TrueSize web" cmd /k "cd /d "%~dp0web" && npm run dev"
) else (
  start "TrueSize web" cmd /k "cd /d "%~dp0web" && npm run build && npm run start"
)

echo.
echo On this laptop: http://localhost:3000   (the web window needs about a minute the first time)
echo.
api\.venv\Scripts\python tools\tunnel.py 3000
pause
exit /b 0

:fail
echo.
echo Setup failed. Read the message above, fix it, and run start.bat again.
pause
exit /b 1
