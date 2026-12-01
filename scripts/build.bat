@echo off
REM ==========================================================================
REM Build-Skript fuer "Digitale Anwesenheit"
REM
REM  1) Kompiliert gui.py mit Nuitka (standalone EXE + Ressourcen)
REM  2) Baut den Windows-Installer mit InnoSetup
REM
REM Voraussetzungen:
REM   - Python 3.10+ im PATH
REM   - pip install -r requirements.txt
REM   - InnoSetup 6 installiert
REM     (ISCC.exe entweder im PATH oder in C:\Program Files (x86)\Inno Setup 6\)
REM ==========================================================================

setlocal enableextensions enabledelayedexpansion

REM ---- Projekt-Root ermitteln (ein Verzeichnis ueber diesem Skript) ----
pushd "%~dp0.."
set "ROOT=%CD%"
popd

echo.
echo ==========================================================================
echo  Digitale Anwesenheit - Build
echo  Projekt-Root: %ROOT%
echo ==========================================================================
echo.

REM ---- Python pruefen ----
where python >nul 2>&1
if errorlevel 1 (
    echo [FEHLER] Python nicht im PATH gefunden.
    exit /b 1
)

REM ---- In src wechseln (Nuitka nimmt relative Pfade) ----
cd /d "%ROOT%\src"

echo [1/3] Nuitka-Build startet...
echo.

python -m nuitka ^
    --standalone ^
    --jobs=3 ^
    --assume-yes-for-downloads ^
    --windows-console-mode=disable ^
    --enable-plugin=tk-inter ^
    --windows-icon-from-ico="%ROOT%\assets\icon.ico" ^
    --output-dir="%ROOT%\build" ^
    --include-data-dir=templates=templates ^
    --include-data-dir=static=static ^
    gui.py

if errorlevel 1 (
    echo.
    echo [FEHLER] Nuitka-Build fehlgeschlagen.
    cd /d "%ROOT%"
    exit /b 1
)

echo.
echo [2/3] Nuitka-Build erfolgreich.
echo       Ergebnis: %ROOT%\build\gui.dist\gui.exe
echo.

REM ---- Zurueck ins Root ----
cd /d "%ROOT%"

REM ---- InnoSetup-Compiler suchen ----
set "ISCC="
where ISCC.exe >nul 2>&1
if not errorlevel 1 (
    set "ISCC=ISCC.exe"
) else (
    if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
    if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe"      set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
)

if "%ISCC%"=="" (
    echo [WARNUNG] InnoSetup nicht gefunden. Installer wird uebersprungen.
    echo           Download: https://jrsoftware.org/isinfo.php
    exit /b 0
)

echo [3/3] InnoSetup-Build startet...
echo       ISCC: %ISCC%
echo.

"%ISCC%" "%ROOT%\installer\setup.iss"

if errorlevel 1 (
    echo.
    echo [FEHLER] InnoSetup-Build fehlgeschlagen.
    exit /b 1
)

echo.
echo ==========================================================================
echo  FERTIG
echo ==========================================================================
echo  EXE:        %ROOT%\build\gui.dist\gui.exe
echo  Installer:  %ROOT%\dist\AnwesenheitSetup-*.exe
echo ==========================================================================

endlocal
exit /b 0
