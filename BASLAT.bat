@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "server.py" goto missing
if exist "runtime\python.exe" goto portable
if exist ".python-3.12.10-x64\python.exe" goto local
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto installed
echo Python bulunamadi. Windows x64 icin python.org adresinden tasinabilir Python indiriliyor.
echo Dosyalar sadece panel klasorune acilacak. Sistem kurulumu yapilmaz.
powershell.exe -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; $root=(Get-Location).Path; $dest=Join-Path $root '.python-3.12.10-x64';" ^
 "$temp=New-Item -ItemType Directory -Path (Join-Path $root ([guid]::NewGuid().ToString()));" ^
 "try { $zip=Join-Path $temp.FullName 'runtime.zip'; $dir=Join-Path $temp.FullName 'runtime';" ^
 "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
 "Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $zip -TimeoutSec 90;" ^
 "if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') { throw 'Python ZIP dogrulanamadi' };" ^
 "Expand-Archive -LiteralPath $zip -DestinationPath $dir; [IO.Directory]::Move($dir,$dest)" ^
 "} finally { Remove-Item -LiteralPath $temp.FullName -Recurse -Force }"
if errorlevel 1 goto failed
:local
".python-3.12.10-x64\python.exe" server.py
goto done
:portable
"runtime\python.exe" server.py
goto done
:launcher
py -3 server.py
goto done
:installed
python server.py
goto done
:missing
echo server.py bulunamadi. ZIP dosyasinin tamamini klasore cikarin.
goto error
:failed
echo Indirme basarisiz. Internet baglantisini ve klasor yazma iznini kontrol edin.
echo Alternatif olarak Python 3.12 kurup BASLAT.bat dosyasini tekrar acin.
:error
pause
popd
exit /b 1
:done
if errorlevel 1 goto error
popd
exit /b 0
