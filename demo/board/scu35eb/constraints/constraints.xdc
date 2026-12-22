# Define main clock 100 MHz
create_clock -period 9.99 -name SYSTEM_R_CLK_P -waveform {0.000 4.995} [get_ports SYSTEM_R_CLK_P]

# PINOUT
# 100 MHz clock
set_property PACKAGE_PIN E23      [get_ports "SYSTEM_R_CLK_N"];# Bank  46 VCCO - VR_VCCO_47_1V8 - IO_L14N_T2L_N3_GC_46
set_property IOSTANDARD  LVDS     [get_ports "SYSTEM_R_CLK_N"];# Bank  46 VCCO - VR_VCCO_47_1V8 - IO_L14N_T2L_N3_GC_46
set_property PACKAGE_PIN F23      [get_ports "SYSTEM_R_CLK_P"];# Bank  46 VCCO - VR_VCCO_47_1V8 - IO_L14P_T2L_N2_GC_46
set_property IOSTANDARD  LVDS     [get_ports "SYSTEM_R_CLK_P"];# Bank  46 VCCO - VR_VCCO_47_1V8 - IO_L14P_T2L_N2_GC_46

#UART - TX -  Arduino shield connector UART_RX
set_property PACKAGE_PIN D7       [get_ports "SHIELD_DIO_1"];# Bank  66 VCCO - VR_VCCO_65_66_67_68_3V3 - IO_L23N_HDGC_66
set_property IOSTANDARD  LVCMOS33 [get_ports "SHIELD_DIO_1"];# Bank  66 VCCO - VR_VCCO_65_66_67_68_3V3 - IO_L23N_HDGC_66

#UART - RX -  Arduino shield connector UART_TX  
set_property PACKAGE_PIN A10      [get_ports "SHIELD_DIO_0"];# Bank  66 VCCO - VR_VCCO_65_66_67_68_3V3 - IO_L22P_HDGC_66
set_property IOSTANDARD  LVCMOS33 [get_ports "SHIELD_DIO_0"];# Bank  66 VCCO - VR_VCCO_65_66_67_68_3V3 - IO_L22P_HDGC_66

#LED BLUE
set_property PACKAGE_PIN Y20      [get_ports "LED1_BLUE"];# Bank  45 VCCO - VR_VCCO_45_46_ADJ - IO_L17N_45
set_property IOSTANDARD  LVCMOS18 [get_ports "LED1_BLUE"];# Bank  45 VCCO - VR_VCCO_45_46_ADJ - IO_L17N_45

#SW button
set_property PACKAGE_PIN AB22     [get_ports "GPIO_SW_N"];
set_property IOSTANDARD  LVCMOS18 [get_ports "GPIO_SW_N"];

#False pathrs
set_false_path \
  -from [get_pins clk_rst_gen_inst/rst0_reg/C]