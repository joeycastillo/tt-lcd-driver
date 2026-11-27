![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# 4×12 segment LCD driver for Tiny Tapeout

## Lesson Plan

| # | Block                        | File                 | Status |
| - | ---------------------------- | -------------------- | ------ |
| 1 | Prescaler                    | `src/prescaler.v`    |        |
| 2 | Phase sequencer              | `src/phase_seq.v`    |        |
| 3 | Output stage                 | `src/lcd_out.v`      |        |
| 4 | Synchronizer / edge detector | `src/sync_edge.v`    |        |
| 5 | SPI receiver                 | `src/spi_rx.v`       |        |
| 6 | Frame buffer                 | `src/frame_buffer.v` |        |
| 7 | Top level project            | `src/project.v`      |        |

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

This is the template's Makefile flow, the same one TT's CI runs.

```sh
cd test && make -B && cd ..                      # RTL simulation
```

The log ends with `TESTS=n PASS=n FAIL=0`. The waveform is `test/tb.fst`.

### Waveforms

```sh
surfer test/tb.fst
surfer test/unit/sim_build/<module>/<module>.fst
```

### See the gates

Synthesizes one module with Yosys, prints the cell count and writes an RTL diagram to `build/<module>_rtl.svg`.

```sh
scripts/gates.sh <module> src/<file>.v [more files…]
PRE="chparam -set DIV 5 prescaler" scripts/gates.sh prescaler src/prescaler.v   # override a parameter
```

Reading Yosys's cell names: `$_SDFF_PN0_` is a flop with a synchronous reset (positive clock edge, active-low reset, resets to 0); `$_SDFFE_PN0P_` adds an active-high enable; `$_AND_`, `$_XOR_`, `$_MUX_` are single gates; `$_ANDNOT_` is `a & ~b`.

### Lint

```sh
verilator --lint-only -Wall src/<file>.v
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
