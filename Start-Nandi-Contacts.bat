@echo off
setlocal
cd /d "%~dp0"
set "GENIE_GUI=qt"
call run_app.bat --contact-map
