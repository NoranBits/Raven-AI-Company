@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 90
cl /std:c++20 /EHsc /W4 /diagnostics:column candidate.cpp /Fe:candidate.exe /Fo:candidate.obj > compile.stdout 2> compile.stderr
set "compile_exit=%ERRORLEVEL%"
> compile-exit.txt echo %compile_exit%
if not "%compile_exit%"=="0" exit /b %compile_exit%
candidate.exe > candidate.stdout 2> candidate.stderr
set "candidate_exit=%ERRORLEVEL%"
> candidate-exit.txt echo %candidate_exit%
exit /b 0