@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\index.html" (
  echo Preparing Hotel Explorer from source. Node.js and npm are required.
  call npm ci
  if errorlevel 1 goto failed
  call npm run build
  if errorlevel 1 goto failed
)
where python >nul 2>&1
if errorlevel 1 (
  call npm run preview -- --port 4173 --strictPort
  if errorlevel 1 goto failed
  exit /b 0
)
echo Three Seasons Hotel Explorer
echo Open http://127.0.0.1:4173/ in Chrome or Edge.
echo If a preview is already running at this address, use that window.
echo Press Ctrl+C to stop the local server.
python -m http.server 4173 --bind 127.0.0.1 --directory dist
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check the messages above and the setup section in README.md.
pause
exit /b 1
