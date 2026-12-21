@echo off
setlocal
cd /d "%~dp0"
echo.
echo === LoL Pick Helper - gerando o instalador ===
echo.

where py >nul 2>nul
if errorlevel 1 goto nopython

echo [1/3] Instalando as dependencias (requirements-dev.txt)...
py -m pip install -r requirements-dev.txt
if errorlevel 1 goto fail

echo.
echo [2/3] Criando o programa (.exe)...
py -m PyInstaller --noconfirm --clean --onedir --windowed --name LoLPickHelper --icon app.ico --add-data "default_config.json;." --add-data "ui;ui" --add-data "docs\data\curated.json;docs\data" --collect-all webview --collect-submodules winrt --hidden-import shop --hidden-import PIL.ImageGrab main.py
if errorlevel 1 goto fail

echo.
echo [3/3] Criando o instalador...
if not exist MicrosoftEdgeWebview2Setup.exe powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile 'MicrosoftEdgeWebview2Setup.exe'"
if not exist MicrosoftEdgeWebview2Setup.exe (
  echo Nao consegui baixar o instalador do WebView2. Confira a internet e rode de novo.
  goto fail
)
for /f "delims=" %%v in ('py -c "import core; print(core.APP_VERSION)"') do set "APPVER=%%v"
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" goto noinno
"%ISCC%" "/DMyAppVersion=%APPVER%" installer.iss
if errorlevel 1 goto fail

echo.
echo Pronto! O instalador esta na pasta Output:
dir /b Output\*.exe
explorer Output
goto end

:noinno
echo.
echo O programa foi criado em dist\LoLPickHelper\LoLPickHelper.exe
echo e ja pode ser usado direto de la.
echo.
echo Para gerar tambem o instalador, instale o Inno Setup 6
echo (https://jrsoftware.org/isdl.php) e rode este arquivo de novo.
goto end

:nopython
echo O Python nao foi encontrado.
echo Instale o Python 3 em https://www.python.org/downloads/
echo (marque "Add python.exe to PATH" na instalacao) e rode este arquivo de novo.
goto end

:fail
echo.
echo Algo deu errado. Veja a mensagem acima.

:end
echo.
pause
