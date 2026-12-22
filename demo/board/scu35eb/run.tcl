##########################################################################################
## CREATE PROJECT
##########################################################################################

# Project name
set project_name "top"

# Working directory
set work_dir ""

# Create project
create_project $project_name $work_dir -part xcsu35p-sbvb625-2-e

# Add source files
add_files -norecurse {../../../uart_register_bridge/src/version_pkg.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/utilities_pkg.vhd}
add_files -norecurse {../../../uart_register_bridge/src/uart_axi_lite_bridge.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/uart.vhd}
add_files -norecurse {../../../uart_register_bridge/src/system_module.vhd}
add_files -norecurse {../../../uart_register_bridge/src/timestamp_pkg.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/crc_checksum.vhd}
add_files -norecurse {../../../uart_register_bridge/src/axil_end_bridge.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/axi_lite_slave_pkg.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/axi_lite_slave.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/axi_lite_interconnect_pkg.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/axi_lite_interconnect.vhd}
add_files -norecurse {../../../uart_register_bridge/rtl_common/src/axi_interconnect_single.vhd}
add_files -norecurse {../../../uart_register_bridge/src/uart_bank_bridge.vhd}
add_files -norecurse {../../../uart_register_bridge/src/bank_end_bridge.vhd}
add_files -norecurse {../../../../src/bm_axis_rtl.vhd}
add_files -norecurse {../../../../src/bm_axis_rtl_wrapper.vhd}
add_files -norecurse {../../../../src/bm_histogram_axi.vhd}
add_files -norecurse {../../../../src/bm_histogram_engine.vhd}
add_files -norecurse {../../../../src/bm_log.vhd}
add_files -norecurse {../../../../src/bm_products.vhd}
add_files -norecurse {../../../../src/bm_rtl_constants_pkg.vhd}
add_files -norecurse {../../../../src/bm_rtl_pkg.vhd}
add_files -norecurse {../../../../src/bm_sqrt.vhd}
add_files -norecurse {../../../../src/bm_trig.vhd}
add_files -norecurse {../src/top_integration_pkg.vhd}
add_files -norecurse {../src/top_integration.vhd}
add_files -norecurse {../src/clk_rst_gen.vhd}
add_files -norecurse {../src/top.vhd}


# Add constraints
add_files -fileset constrs_1 {../constraints/constraints.xdc}

# Specify libraries
foreach file [get_files -filter {FILE_TYPE == VHDL}] {
    set_property library work $file
}

# Specify the top file
set_property top top [current_fileset]

# Target language
set_property target_language VHDL [current_project]

# Report options
set_property OPTIONS.hierarchical {true} [get_report_config -of_objects [get_runs synth_1] {synth_1_synth_report_utilization_0}]
set_property OPTIONS.hierarchical {true} [get_report_config -of_objects [get_runs impl_1] {impl_1_place_report_utilization_0}]

# Disable incremental synthesis
set_property AUTO_INCREMENTAL_CHECKPOINT 0 [get_runs synth_1]
set_property INCREMENTAL_CHECKPOINT {} [get_runs synth_1]

##########################################################################################
## SYNTHESIS
##########################################################################################
# Launch the synthesis
launch_runs synth_1 -jobs 4

#Wait vivado to finish
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] != "100%"} {
   error "ERROR: synth_1 failed"
}

##########################################################################################
## IMPLEMENTATION
##########################################################################################
# Launch the implementation
launch_runs impl_1 -jobs 4

#Wait vivado to finish
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] != "100%"} {
   error "ERROR: impl_1 failed"
}

##########################################################################################
## BITSTREAM
##########################################################################################
# Launch the bitstream generation
launch_runs impl_1 -to_step write_bitstream -jobs 4

#Wait vivado to finish
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] != "100%"} {
   error "ERROR: impl_1 failed"
}
