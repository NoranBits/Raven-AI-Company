@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 90
cl /std:c++20 /EHsc /W4 /diagnostics:column v6-cpp.cpp /Fe:v6-cpp.exe /Fo:v6-cpp.obj > v6-compile.stdout 2> v6-compile.stderr
set "compile_exit=%ERRORLEVEL%"
> v6-compile-exit.txt echo %compile_exit%
if not "%compile_exit%"=="0" exit /b %compile_exit%
v6-cpp.exe > v6-cpp.stdout 2> v6-cpp.stderr
set "run_exit=%ERRORLEVEL%"
> v6-cpp-exit.txt echo %run_exit%
exit /b 0
