@echo off
rem Legacy launcher: .bat windows necessarily open a CMD briefly.
rem For silent startup double-click LANCER_DAAT_DIAG.vbs instead.
start "" wscript.exe "%~dp0LANCER_DAAT_DIAG.vbs"
