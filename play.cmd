@echo off
pushd "%~dp0"
call build.cmd || exit /b 1
"..\..\Emulators\mednafen\mednafen.exe" "build\game.cue"
popd
