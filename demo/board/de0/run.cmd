
@echo off
setlocal

set "QUARTUS_BIN=C:\Tools\altera\13.1\quartus\bin"
set "PROJECT=top"
set "REVISION=top"

rem -----------------------------------------
rem Navigate timestamp script
rem -----------------------------------------
cd ..
cd ..
cd uart_register_bridge
cd rtl_common
cd script
python generate_timestamp_pkg.py
copy /Y "..\..\src\timestamp_pkg.vhd" "..\..\..\board\de0\src\"
cd ..
cd ..
cd ..
cd board
cd de0

rem -----------------------------------------
rem Navigate to Quartus project
rem -----------------------------------------
cd prj

rem -----------------------------------------
rem Quartus compilation
rem -----------------------------------------

"%QUARTUS_BIN%\quartus_map.exe" ^
    --read_settings_files=on ^
    --write_settings_files=off ^
    %PROJECT% ^
    -c %REVISION%
if errorlevel 1 exit /b 1

"%QUARTUS_BIN%\quartus_fit.exe" ^
    --read_settings_files=off ^
    --write_settings_files=off ^
    %PROJECT% ^
    -c %REVISION%
if errorlevel 1 exit /b 1

"%QUARTUS_BIN%\quartus_asm.exe" ^
    --read_settings_files=off ^
    --write_settings_files=off ^
    %PROJECT% ^
    -c %REVISION%
if errorlevel 1 exit /b 1

"%QUARTUS_BIN%\quartus_sta.exe" ^
    %PROJECT% ^
    -c %REVISION%
if errorlevel 1 exit /b 1

echo.
echo Compilation completed successfully.

endlocal
exit /b 0
