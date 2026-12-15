@echo off
rem Compila el .exe y el instalador en Windows. Requiere Python 3.12 e Inno Setup 6.
setlocal
cd /d "%~dp0\.."
py -3.12 -m venv .venv-build || goto :error
call .venv-build\Scripts\activate || goto :error
python -m pip install --upgrade pip || goto :error
pip install . pyinstaller || goto :error
pyinstaller packaging\pitch-replay.spec --noconfirm || goto :error
set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" (
  echo.
  echo Listo: dist\PitchReplay\PitchReplay.exe  ^(portable^)
  echo Para crear el instalador instala Inno Setup 6 y vuelve a ejecutar este script.
  exit /b 0
)
"%ISCC%" packaging\installer.iss || goto :error
echo.
echo Listo: installer\PitchReplay-Setup.exe
exit /b 0
:error
echo.
echo Algo ha fallado. Revisa el mensaje de arriba.
exit /b 1
