@echo off
setlocal
cd /d "%~dp0"
rem Lanceur de secours : une fenetre CMD peut apparaitre brievement.
rem Double-cliquer LANCER_DAAT_DIAG.pyw pour eviter toute console.
where pyw.exe >nul 2>&1
if not errorlevel 1 (
    start "" /D "%~dp0" pyw.exe -3 "%~dp0LANCER_DAAT_DIAG.pyw"
    exit /b 0
)
where pythonw.exe >nul 2>&1
if not errorlevel 1 (
    start "" /D "%~dp0" pythonw.exe "%~dp0LANCER_DAAT_DIAG.pyw"
    exit /b 0
)
for %%V in (315 314 313 312 311 310) do (
    if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\pythonw.exe" (
        start "" /D "%~dp0" "%LOCALAPPDATA%\Programs\Python\Python%%V\pythonw.exe" "%~dp0LANCER_DAAT_DIAG.pyw"
        exit /b 0
    )
)
echo Python avec Tkinter introuvable (pyw.exe ou pythonw.exe).
pause
exit /b 1
