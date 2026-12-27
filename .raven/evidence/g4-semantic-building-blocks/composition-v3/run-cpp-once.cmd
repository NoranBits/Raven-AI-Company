@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 90
cl /Bv > .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cl-version.txt 2>&1
for %%N in (0 1 2 32) do call :build %%N
if errorlevel 1 exit /b %ERRORLEVEL%
exit /b 0
:build
cl /std:c++20 /EHsc /W4 /diagnostics:column .raven\evidence\g4-semantic-building-blocks\composition-v3\sources\v7-cpp-%1-iterations.cpp /Fe:.raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.exe /Fo:.raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.obj > .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.compile.stdout 2> .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.compile.stderr
set "compile_exit=%ERRORLEVEL%"
> .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.compile-exit.txt echo %compile_exit%
if not "%compile_exit%"=="0" exit /b %compile_exit%
.raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.exe > .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.stdout 2> .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.stderr
set "run_exit=%ERRORLEVEL%"
> .raven\evidence\g4-semantic-building-blocks\composition-v3\runtime\cpp-%1.exit.txt echo %run_exit%
exit /b 0
