"""Build one module with Icarus Verilog and run its cocotb tests.

Each lesson's test file calls run_unit() from a plain pytest function,
so `pytest test/unit` runs every lesson and `pytest test/unit/test_l1_prescaler.py`
runs one. Waveforms land in test/unit/sim_build/<module>/.
"""
from pathlib import Path

from cocotb_tools.runner import get_runner

HERE = Path(__file__).resolve().parent
SRC = HERE.parent.parent / "src"


def run_unit(toplevel, sources, test_module, parameters=None, tag=""):
    build_dir = HERE / "sim_build" / (toplevel + tag)
    runner = get_runner("icarus")
    runner.build(
        sources=[SRC / s for s in sources],
        hdl_toplevel=toplevel,
        parameters=parameters or {},
        build_dir=build_dir,
        always=True,
        waves=True,
        timescale=("1ns", "1ps"),
    )
    runner.test(
        hdl_toplevel=toplevel,
        test_module=test_module,
        build_dir=build_dir,
        test_dir=build_dir,
        waves=True,
    )
