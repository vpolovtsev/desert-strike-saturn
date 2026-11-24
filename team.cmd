@echo off
setlocal
rem Prefer the workstation launcher: it sets the F: session/temp and M: runtime paths.
set "OMP=F:\omp\bin\omp.cmd"
if exist "%OMP%" goto run
where omp >nul 2>nul || (echo omp is not installed on PATH. >&2 & exit /b 1)
set "OMP=omp"
:run
"%OMP%" --cwd "%~dp0." %*
