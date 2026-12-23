
@echo off
setlocal
cd /d "%~dp0\.."

echo ==========================================
echo       COMPILANDO PITCH REPLAY
echo ==========================================

py -3.12 -m venv .venv-build || goto :error
call .venv-build\Scripts\activate || goto :error

python -m pip install --upgrade pip || goto :error

echo.
echo Instalando PitchReplay y dependencias del extractor...
pip install ".[extract]" pyinstaller || goto :error

echo.
echo Compilando aplicacion principal...
pyinstaller packaging\pitch-replay.spec --noconfirm --clean || goto :error

echo.
echo Compilando extractor...
pyinstaller packaging\pitch-replay-extractor.spec --noconfirm --clean || goto :error

set ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe
if not exist "%ISCC%" set ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe

if not exist "%ISCC%" (
    echo.
    echo ERROR: No se encuentra Inno Setup 6.
    echo Instala Inno Setup 6 y vuelve a ejecutar este archivo.
    goto :error
)

echo.
echo Generando instalador unico...
"%ISCC%" packaging\installer.iss || goto :error

echo.
echo ==========================================
echo COMPILACION COMPLETADA
echo ==========================================
echo Instalador: installer\PitchReplay-Setup.exe
exit /b 0

:error
echo.
echo ==========================================
echo ERROR EN LA COMPILACION
echo Revisa el mensaje anterior.
echo ==========================================
exit /b 1
