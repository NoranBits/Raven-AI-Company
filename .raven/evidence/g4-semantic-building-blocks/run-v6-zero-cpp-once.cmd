@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 90
cl /std:c++20 /EHsc /W4 /diagnostics:column v6-zero-cpp.cpp /Fe:v6-zero-cpp.exe /Fo:v6-zero-cpp.obj > v6-zero-compile.stdout 2> v6-zero-compile.stderr
set "compile_exit=%ERRORLEVEL%"
> v6-zero-compile-exit.txt echo %compile_exit%
if not "%compile_exit%"=="0" exit /b %compile_exit%
v6-zero-cpp.exe > v6-zero-cpp.stdout 2> v6-zero-cpp.stderr
set "run_exit=%ERRORLEVEL%"
> v6-zero-cpp-exit.txt echo %run_exit%
exit /b 0
