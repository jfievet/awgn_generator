rem -----------------------------------------
rem Navigate timestamp script
rem -----------------------------------------
cd ..
cd ..
cd uart_register_bridge
cd rtl_common
cd script
python generate_timestamp_pkg.py
copy /Y "..\..\src\timestamp_pkg.vhd" "..\..\..\board\scu35eb\src\"
cd ..
cd ..
cd ..
cd board
cd scu35eb

REM -------- Run Vivado
call C:\Tools\Xilinx\2025.1\Vivado\.settings64-Vivado.bat
rmdir /S /Q tmp
mkdir tmp
copy /Y *.tcl .\tmp
cd tmp
vivado -mode batch -source run.tcl
cd ..