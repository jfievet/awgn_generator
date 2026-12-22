# awgn_generator
FPGA based AWGN generator using Box Muller

## Synthesizable implementation

`src/bm_axis_rtl.vhd` exposes the same generics and AXI Stream ports as
`bm_axis_behavioral`. Compile `src/bm_rtl_constants_pkg.vhd` and
`src/bm_rtl_pkg.vhd` first, then the functional blocks `src/bm_log.vhd`,
`src/bm_sqrt.vhd`, `src/bm_trig.vhd`, and `src/bm_products.vhd`, followed by
`src/bm_axis_rtl.vhd` and its wrapper. The RTL does not use the behavioral
packages. The blocks share `bm_config_t` and `bm_token_t` from `bm_rtl_pkg`.

`bm_log` owns U1 normalization and the logarithmic pipeline; `bm_sqrt` adapts
its input, extracts the root, and rounds the radius. `bm_trig` computes the
parallel phase branch. `bm_products` applies the quadrant, multiplies, and
converts the output format. `bm_axis_rtl` retains the PRNG, stream control,
serializer, cached sample, and branch alignment. Each block uses the same
clock, synchronous active-low reset, and global `advance` enable.

An input beat is an unsigned 32-bit sample count. A zero count does nothing.
Only one command is active at a time. The output contains signed fixed-point
samples, sign extended to a whole number of bytes. The binary point is set by
`BM_OUTPUT_FRAC_BITS`.

The logarithm and integer square root form one registered branch; sine/cosine
form a parallel registered branch. Each CORDIC/root iteration has its own
register stage. Alignment registers join the branches before the products and
output conversion. One pair is launched every two enabled clocks and serialized
as `z0`, then `z1`, giving one output sample per clock after pipeline fill when
the receiver remains ready. Initial latency and gaps between commands are
allowed. An unused `z1` is retained across odd-sized commands and travels through
the pipeline at the start of the next command to preserve continuous output
within that command.

Backpressure freezes the pipeline and serializer together. Reset is active low
and synchronous; it clears all registers and restores the configured PRNG seed.
The generator sources have no signal declaration initializers or process-local
variables. The histogram extension uses process-local variables for decoding and
arithmetic, with explicit synchronous reset for all persistent control state.
The design uses portable numeric_std arithmetic and inferrable multipliers;
frequency, DSP mapping, and resource usage require synthesis on the target FPGA.

`sim/run_bm_axis_behavioral_tb.py` runs only the behavioral testbench.
`sim/run_bm_axis_rtl_tb.py` runs only `tb/bm_axis_rtl_tb.vhd`, including the
behavioral sources needed as its reference.
The RTL tests compare accepted samples against the independent behavioral model,
check continuous throughput and stability under backpressure, and cover null,
odd/even successive commands and reset during operation. Configurations cover
32/64-bit PRNGs, rounding, and overflow modes. The default configuration also
compares the first 100 integers in `model/samples_raw.txt`; other configurations
use the behavioral reference because that file represents the default settings.
These tests are provided for execution by the user; no compilation, simulation,
or synthesis was performed while adding the RTL.


## Resource-oriented RTL refactor

The generator keeps an odd command's cached partner in `cached_sample` until
the returning `single` token consumes it; the sample no longer travels through
every arithmetic register. Results remain ordered, and no new command starts
before the current command's final output transfer, so a later odd pair cannot
overwrite the cache before that consumption.

Branch alignment delays only the `BM_U2_BITS` phase before the trig CORDIC.
Its delay is `max(T_IN, BM_TRIG_ITERATIONS+1) - (BM_TRIG_ITERATIONS+1)`;
zero delay is supported. Both branches retain their original joining cycle,
and the phase delay uses the same synchronous reset and global enable.
The trig branch computes unconditionally: its token's VALID is not used at
the join, whose metadata comes from the radius branch.

CORDIC X/Y updates use one width-limited controlled adder per result. An
extra low column supplies the subtraction carry-in in the same addition;
arithmetic shifts precede truncation, and results are sign extended only after
modular wrapping. Z selects a precomputed positive or negative angle and adds
it. The root pipeline uses one zero-extended subtraction for both the trial
comparison and the accepted remainder. Its high bit is the unsigned borrow;
each stage has only `i+1` root bits. The configured remainder width preserves
the original mask and contains the trial because it is at least `NS+2`.

Public generics/ports, arithmetic formats, iterations, PRNG sequencing,
serializer, output schedule, histogram and counter widths are unchanged.
The behavioral VHDL and C models remain independent and unchanged.

The default cache/phase changes structurally remove approximately 1560 and
910 data-register bits respectively. These are estimates, not measured device
savings; LUT sharing, packing, Fmax and the 20% resource targets require a new
synthesis report. The old reports describe the generator without the histogram.

Additional tests are supplied in `tb/bm_datapath_resources_tb.vhd` and the
extended stream testbench. They cover modular-adder boundaries for widths
4..60, exhaustive small-format root/phase sweeps against the independent model,
rounding and overflow, pipeline stalls, cached singles, reset, unchanged first
VALID latency, unequal CORDIC widths, and positive/zero phase alignment delay.
The stream configurations include both PRNG widths with every rounding/overflow
combination, equal branch lengths and a longer trig branch.

For user execution from the repository root:

```text
python sim/run_bm_axis_rtl_tb.py
python sim/run_bm_histogram_axi_tb.py
```

The second command checks integration and retains VHDL-1993 compilation of RTL.
The sample-file testcase uses `model/samples_raw.txt` only for the original
default configuration. No compilation, elaboration, simulation or synthesis
was run for this refactor; the new tests have not been executed.

## AXI4-Lite histogram analyzer

`src/bm_histogram_axi.vhd` integrates the real generator with a synchronous BRAM
histogram, 64-bit statistical counters and a 32-bit AXI4-Lite slave. See
[the register and integration guide](docs/bm_histogram_axi.md) for the complete
register map, coherent reads, START/CONTINUE/CLEAR semantics and limitations.

The new synthesizable modules use VHDL-1993-compatible constructs. The dedicated
`sim/run_bm_histogram_axi_tb.py` registers RTL in VHDL-1993 mode and testbenches
in VHDL-2008 mode. The testbenches and scripts are provided without execution;
no compilation, simulation or synthesis was performed for this addition.
