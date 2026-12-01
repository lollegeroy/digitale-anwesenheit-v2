@echo off
REM ==========================================================================
REM Entfernt Build-Artefakte.
REM ==========================================================================
setlocal
pushd "%~dp0.."
echo Entferne build\ ...
if exist build rmdir /s /q build
echo Entferne dist\ ...
if exist dist rmdir /s /q dist
echo Entferne __pycache__ ...
for /d /r %%i in (__pycache__) do @if exist "%%i" rmdir /s /q "%%i"
echo Fertig.
popd
endlocal
