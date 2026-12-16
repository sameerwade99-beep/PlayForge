@echo off
setlocal
for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%i"
call "%VS%\Common7\Tools\VsDevCmd.bat" -arch=x64 || exit /b 1
cd /d "%~dp0"
for %%s in (vs ps) do (
  fxc /nologo /WX /T %%s_4_0_level_9_3 /E %%s /Fh %%s.h /Vn %%sCode triangle.hlsl || exit /b 1
)
set "flags=/nologo /TC /O2 /GS- /Zl /W3 /WX triangle.c /link /nodefaultlib /entry:mainCRTStartup /subsystem:console /Brepro kernel32.lib d3d11.lib"
cl /DCONTROL /Fe:control.exe %flags% || exit /b 1
control.exe > control.packed || exit /b 1
cl /Fe:pf298.exe %flags% || exit /b 1
dumpbin /imports pf298.exe
