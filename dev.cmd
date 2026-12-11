@echo off
setlocal
python "%~dp0tools\dev.py" %*
exit /b %errorlevel%
