"""Lesson 2: phase sequencer."""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly

from unit_runner import run_unit


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.tick.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1


async def read_phase(dut):
    await ReadOnly()
    return (int(dut.com.value) << 1) | int(dut.pol.value)


@cocotb.test()
async def steps_through_eight_phases(dut):
    """Each tick advances one phase: COM0 low, COM0 high, COM1 low ... then wraps."""
    await start(dut)
    await FallingEdge(dut.clk)
    assert await read_phase(dut) == 0, "should start at COM0, pol 0"
    for step in range(1, 20):
        await FallingEdge(dut.clk)
        dut.tick.value = 1                 # one-clock pulse
        await FallingEdge(dut.clk)
        dut.tick.value = 0
        assert await read_phase(dut) == step % 8, f"after {step} ticks"


@cocotb.test()
async def holds_without_tick(dut):
    """No tick, no change, however long you wait."""
    await start(dut)
    await FallingEdge(dut.clk)
    dut.tick.value = 1
    await FallingEdge(dut.clk)
    dut.tick.value = 0
    before = await read_phase(dut)
    for _ in range(50):
        await FallingEdge(dut.clk)
        assert await read_phase(dut) == before


def test_phase_seq():
    run_unit("phase_seq", ["phase_seq.v"], "test_l2_phase_seq")
