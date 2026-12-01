@echo off
REM ==========================================================================
REM Startet die App im Entwicklungs-Modus (ohne Nuitka-Kompilierung).
REM ==========================================================================
setlocal
pushd "%~dp0..\src"
python gui.py
popd
endlocal
