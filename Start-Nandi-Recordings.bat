@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\data\audio-runtime;%PYTHONPATH%"
set "GENIE_GUI=qt"
call run_app.bat
