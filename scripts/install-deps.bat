@echo off
REM ==========================================================================
REM Installiert alle Python-Abhaengigkeiten.
REM ==========================================================================
setlocal
pushd "%~dp0.."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
popd
endlocal
