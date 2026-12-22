#Running with VUNIT revision from 21/12/2024 12:22:36 AM - SHA-1: 95f5959ea2a6b72d3cb3e774c5f6ae263832b512

from pathlib import Path
from vunit import VUnit

ROOT = Path(__file__).parent / "../"

# Call Vunit addons
VU = VUnit.from_argv()
VU.add_vhdl_builtins()
VU.add_verification_components()

# Source files
LIB = VU.add_library("lib")
LIB.add_source_files(ROOT / "tb" / "model" / "bm_constants_pkg.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "tb" / "model" / "bm_behavioral_pkg.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "tb" / "model" / "bm_axis_behavioral.vhd", vhdl_standard="2008")
# Independent synthesizable implementation and RTL/reference tests.
LIB.add_source_files(ROOT / "src" / "bm_rtl_constants_pkg.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_rtl_pkg.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_log.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_sqrt.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_trig.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_products.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_axis_rtl.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "src" / "bm_axis_rtl_wrapper.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "tb" / "bm_axis_rtl_tb.vhd", vhdl_standard="2008")
LIB.add_source_files(ROOT / "tb" / "bm_datapath_resources_tb.vhd", vhdl_standard="2008")
RTL_TB = LIB.test_bench("bm_axis_rtl_tb")
RTL_TB.set_generic("samples_file", (ROOT / "model" / "samples_raw.txt").resolve().as_posix())
for name, generics in [
    ("default", {}),
    ("prng32", {"prng_bits": 32}),
    ("nearest", {"rounding_mode": 1}),
    ("wrap", {"overflow_mode": 1}),
    ("nearest_wrap", {"rounding_mode": 1, "overflow_mode": 1}),
    ("prng32_nearest", {"prng_bits": 32, "rounding_mode": 1}),
    ("prng32_wrap", {"prng_bits": 32, "overflow_mode": 1}),
    ("prng32_nearest_wrap", {"prng_bits": 32, "rounding_mode": 1, "overflow_mode": 1}),
    # T_IN=60 by default: trig_iterations=59 gives equal branches,
    # and 60 makes the trig branch longer. Both have zero phase delay.
    ("equal_branches", {"trig_iterations": 59}),
    ("trig_longer", {"trig_iterations": 60}),
    ("short_log", {"log_iterations": 4}),
    ("asymmetric_widths", {"log_x_bits": 31, "log_y_bits": 32,
                           "log_xy_frac_bits": 27, "trig_x_bits": 23,
                           "trig_y_bits": 24, "trig_xy_frac_bits": 20}),
]:
    RTL_TB.add_config(name=name, generics=generics)

DATAPATH_TB = LIB.test_bench("bm_datapath_resources_tb")
for rounding in (0, 1):
    for overflow in (0, 1):
        DATAPATH_TB.add_config(
            name=f"round{rounding}_overflow{overflow}",
            generics={"rounding_mode": rounding, "overflow_mode": overflow},
        )

# Modelsim options
#VU.set_sim_option('modelsim.init_files.after_load', [str(ROOT / 'sim' / 'wave_axi_soc_subsystem_tb.do')])
#VU.set_sim_option('modelsim.vsim_flags', ["-voptargs=\"+acc\""])

VU.main()
