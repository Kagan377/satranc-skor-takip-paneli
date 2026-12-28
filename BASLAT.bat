@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 server.py
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python 3 bulunamadi. https://www.python.org/downloads/ adresinden yukleyin.
    echo Kurulumda Add Python to PATH secenegini isaretleyin.
  ) else (
    python server.py
  )
)
pause
