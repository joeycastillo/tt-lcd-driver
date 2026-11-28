"""Lesson 1: prescaler."""
import cocotb
import pytest
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, ReadOnly, RisingEdge

from unit_runner import run_unit


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1


@cocotb.test()
async def tick_every_div_clocks(dut):
    """tick is high for one clock out of every DIV."""
    div = int(dut.DIV.value)
    await start(dut)
    ticks = []
    for cycle in range(div * 6):
        await RisingEdge(dut.clk)
        await ReadOnly()
        if dut.tick.value == 1:
            ticks.append(cycle)
    gaps = [b - a for a, b in zip(ticks, ticks[1:])]
    dut._log.info(f"DIV={div}: ticks at {ticks}")
    assert len(ticks) >= 5, "not enough ticks"
    assert all(g == div for g in gaps), f"gaps between ticks were {gaps}"


@cocotb.test()
async def quiet_in_reset(dut):
    """No ticks while rst_n is low."""
    div = int(dut.DIV.value)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst_n.value = 0
    for _ in range(div * 3):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.tick.value == 0


@pytest.mark.parametrize("div", [5, 64])
def test_prescaler(div):
    run_unit("prescaler", ["prescaler.v"], "test_l1_prescaler",
             parameters={"DIV": div}, tag=f"_div{div}")
