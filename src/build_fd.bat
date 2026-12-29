@echo off
rem Builds Fast Downward with the plug-ins. FD: checkout (default ..\fd_ext), BD: name of the build (default lanes)
setlocal
if not defined FD set "FD=%~dp0..\fd_ext"
if not defined BD set "BD=lanes"
set "VSW=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq delims=" %%i in (`"%VSW%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%i"
if not defined VS echo Visual Studio with the C++ tools was not found& exit /b 1
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
set "PATH=%PATH%;%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja"
cmake -G Ninja -S "%FD%\src" -B "%FD%\builds\%BD%" -DCMAKE_BUILD_TYPE=Release -DUSE_LP=NO >"%FD%\cmake.log" 2>&1
cmake --build "%FD%\builds\%BD%" -j %NUMBER_OF_PROCESSORS% >"%FD%\build.log" 2>&1
echo exit %ERRORLEVEL%
