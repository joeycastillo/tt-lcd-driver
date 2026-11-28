![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# 4×12 segment LCD driver for Tiny Tapeout

This project implements a segment LCD driver using four of Tiny Tapeout's IO pins as common pin drivers, and the remaining output-capable pins as segment drivers. It implements a simple SPI-style interface for writing to its 48-bit framebuffer; once the framebuffer data has been sent, the chip continues to drive the display glass indefinitely.

An external resistor network is required to generate the bias voltages needed to drive raw LCD glass. See [/docs/info.md](/docs/info.md) for details.

Top module: `tt_um_joeycastillo_lcd`.

Target: Tiny Tapeout SKY 26e.

## AI Usage Statement

This repo was set up based on a lesson plan generated using Claude Fable. The lesson plan was designed to teach me (Joey) Verilog through the lens of the Tiny Tapeout project that I've wanted to do for a couple of years now. I wrote all the Verilog myself, by hand on a Saturday, using Claude as a tutor. It generated none of the code in `/src`. 

Claude also prepared tests and helper scripts in its lesson plan; those live in the `tests/` and `scripts/` folders, and are fully AI generated.

The README up to this point has been human authored. The remainder of this file contains the lesson plan and instructions for setup, build and testing, and is fully AI generated.

## Lesson Plan

| # | Block                        | File                 | Status |
| - | ---------------------------- | -------------------- | ------ |
| 1 | Prescaler                    | `src/prescaler.v`    |  done  |
| 2 | Phase sequencer              | `src/phase_seq.v`    |  done  |
| 3 | Output stage                 | `src/lcd_out.v`      |  done  |
| 4 | Synchronizer / edge detector | `src/sync_edge.v`    |  done  |
| 5 | SPI receiver                 | `src/spi_rx.v`       |  done  |
| 6 | Frame buffer                 | `src/frame_buffer.v` |  done  |
| 7 | Top level project            | `src/project.v`      |  done  |

## One-time setup (macOS, Apple Silicon)

System tools come from Homebrew:

```sh
brew install icarus-verilog yosys verilator surfer graphviz python@3.12 gh
```

| Tool | Used for |
| --- | --- |
| Icarus Verilog (`iverilog`) | simulator that cocotb drives (TT CI uses 12; 13 works) |
| Yosys | synthesis, gate counts, RTL diagrams |
| Verilator | lint (TT's flow lints with it too) |
| Surfer | waveform viewer for `.fst` files |
| Graphviz | renders Yosys's diagrams |
| Python 3.12 | cocotb + pytest, in a venv |
| `gh` | GitHub CLI |

Python packages live in a project venv, pinned to the versions TT's CI uses (cocotb 2.1.0, pytest 8.4.2):

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r test/requirements.txt
```

Check the toolchain:

```sh
iverilog -V | head -1
yosys -V
verilator --version
python -c "import cocotb; print(cocotb.__version__)"
```

Known-good versions on this machine (2026-11-27): Icarus 13.0, Yosys 0.71, Verilator 5.054, Surfer 0.7.0, Python 3.12.16, cocotb 2.1.0, pytest 8.4.2.

## Every session

Activate the venv first. Every command below assumes it's active and that you're at the repo root.

```sh
source .venv/bin/activate
```

### Unit tests (one module at a time)

Each lesson has a cocotb test in `test/unit/` that pytest builds and runs against a single module.

```sh
pytest test/unit -v                              # every lesson so far
pytest test/unit/test_l1_prescaler.py -v         # one lesson
```

Waveforms land in `test/unit/sim_build/<module><tag>/<module>.fst`.

### System test (whole chip through the TT pins)

This is the template's Makefile flow, the same one TT's CI runs. `test/test.py` drives only the `tt_um_` pins and feeds them into the glass model.

```sh
cd test && make -B && cd ..                                         # RTL simulation, all tests
cd test && COCOTB_TEST_FILTER=pins_after_reset make -B && cd ..     # one test by name
```

The log ends with `TESTS=n PASS=n FAIL=0`. The waveform is `test/tb.fst`. The tests run at the real 32.768 kHz clock, so each takes a few seconds.

| Test | Checks |
| --- | --- |
| `pins_after_reset` | SEG8–SEG11 always outputs; exactly one COM driven; 512 clocks per frame, 128 per COM; blank display with zero DC after reset |
| `displays_what_you_send` | three random SPI frames decode correctly from the glass's RMS, with zero DC |
| `no_dc_while_updating` | frames arriving at random moments during 8 display frames never put DC on any segment |
| `ignores_broken_frames` | 47- and 49-bit frames leave the display alone |

### Waveforms

```sh
surfer test/tb.fst
surfer test/unit/sim_build/<module>/<module>.fst
```

### See the gates

Synthesizes one module with Yosys, prints the cell count and writes an RTL diagram to `build/<module>_rtl.svg`. The RTL diagram shows word-level blocks (`$add`, `$eq`, `$mux`, flops); the cell count is after those are broken down into single gates.

```sh
scripts/gates.sh <module> src/<file>.v [more files…]
PRE="chparam -set DIV 5 prescaler" scripts/gates.sh prescaler src/prescaler.v   # override a parameter
GATES=1 scripts/gates.sh prescaler src/prescaler.v                              # also draw the gates
scripts/gates.sh tt_um_joeycastillo_lcd src/*.v                                 # the whole chip
```

`GATES=1` also writes `build/<module>_gates.svg`, the synthesized netlist drawn gate by gate. It's readable for small modules and turns into spaghetti for big ones. In it, the rounded boxes like `3:3 - 0:0` aren't gates, just bits picked out of a bus.

Reading Yosys's cell names: `$_SDFF_PN0_` is a flop with a synchronous reset (positive clock edge, active-low reset, resets to 0); `$_SDFF_PP0_` is the same with an active-high reset; `$_SDFFE_PN0P_` adds an active-high enable; `$_AND_`, `$_XOR_`, `$_MUX_` are single gates; `$_ANDNOT_` is `a & ~b`, `$_ORNOT_` is `a | ~b`.

### Lint

```sh
verilator --lint-only -Wall src/<file>.v                                                       # one module
verilator --lint-only -Wall src/sync_edge.v src/spi_rx.v --top-module spi_rx                   # a module with children
verilator --lint-only -Wall -Wno-DECLFILENAME --top-module tt_um_joeycastillo_lcd src/*.v      # the whole design
```

The only expected warning in the finished design is `DECLFILENAME` on `src/project.v`, because the template requires that file name.

## Repo layout

```
├── info.yaml                 # TT project metadata (Lesson 7)
├── docs/info.md              # datasheet text
├── scripts/gates.sh          # "See the gates" helper
├── src/                      # Verilog, one module per lesson; config.json is the template's, leave it alone
├── test/
│   ├── Makefile, tb.v, test.py   # system test (template flow)
│   ├── lcd_model.py          # glass model + SPI driver, shared by all tests
│   └── unit/                 # per-lesson cocotb tests run by pytest
└── LEARNING_LOG.md
```

`build/`, `.venv/`, simulation output and waveforms are git-ignored.

## Tiny Tapeout notes

- After the repo is on GitHub, go to Settings → Pages and set the source to **GitHub Actions**. The GDS workflow's viewer job needs it ([TT FAQ](https://tinytapeout.com/faq/#my-github-action-is-failing-on-the-pages-part)).
- `PROJECT_SOURCES` in `test/Makefile` and `source_files` in `info.yaml` must both list every file in `src/`.
- [TT docs](https://tinytapeout.com) · [Testing guide](https://tinytapeout.com/hdl/testing/) · [Local hardening](https://www.tinytapeout.com/guides/local-hardening/)

## License

Copyright © 2026 Joey Castillo. The design is licensed under the [CERN Open Hardware Licence Version 2 – Permissive](LICENSE) (`CERN-OHL-P-2.0`). Files carried over unchanged from the Tiny Tapeout template keep their [Apache-2.0](LICENSE-Apache-2.0) license; each file's `SPDX-License-Identifier` header says which applies.
