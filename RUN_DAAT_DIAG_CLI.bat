@echo off
setlocal
cd /d "%~dp0"
python "%~dp0daat_diag.py" run complet
exit /b %ERRORLEVEL%
