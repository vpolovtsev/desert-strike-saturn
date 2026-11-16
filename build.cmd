@echo off
setlocal
pushd "%~dp0"
set "KIT=..\..\Compiler"
set "PATH=%CD%\%KIT%\SH_COFF\sh-coff\bin;%PATH%"
set "LIB=%KIT%\SGL_302j\LIB_COFF"
if not exist build\disc mkdir build\disc
for %%F in (workarea battle main) do (
  sh-coff-gcc -m2 -Os -std=gnu99 -fno-builtin -I. -I%KIT%\SGL_302j\INC -c %%F.c -o build\%%F.o || goto failed
)
sh-coff-gcc -m2 -nostartfiles -Wl,--format=coff-sh,-T,../../Compiler/COMMON/nosgl.linker,-e,___Start build/workarea.o build/battle.o build/main.o %LIB%\SEGA_SYS.A %LIB%\LIBCD.A %LIB%\LIBSGL.A %LIB%\LIBSND.A %LIB%\LIBMEM.A -o build/game.coff || goto failed
sh-coff-objcopy -O binary build/game.coff build/disc/0.bin || goto failed
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0disc-header.ps1" || goto failed
%KIT%\TOOLS\mkisofs -quiet -sysid "SEGA SATURN" -volid DESERT_STRIKE -generic-boot build\boot.bin -o build/game.iso build/disc || goto failed
(
echo FILE "game.iso" BINARY
echo   TRACK 01 MODE1/2048
echo     INDEX 01 00:00:00
)>build\game.cue
popd
exit /b 0
:failed
popd
exit /b 1
