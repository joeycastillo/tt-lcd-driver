"""Lesson 4: synchronizer and edge detector."""
import random

import cocotb
import pytest
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge, Timer

from unit_runner import run_unit


@cocotb.test()
async def counts_every_edge_once(dut):
    """Toggle d at random times (not lined up with clk); every edge -> exactly one pulse."""
    idle = int(dut.RESET_VAL.value)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.d.value = idle
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1

    rises = falls = 0

    async def watch():
        nonlocal rises, falls
        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            r, f = int(dut.rise.value), int(dut.fall.value)
            assert not (r and f), "rise and fall in the same clock"
            rises += r
            falls += f

    cocotb.start_soon(watch())

    rng = random.Random(4)
    level, want_rises, want_falls = idle, 0, 0
    for _ in range(40):
        await Timer(round(rng.uniform(35, 120), 3), unit="ns")  # >= 3 clocks apart
        level ^= 1
        dut.d.value = level
        want_rises += level
        want_falls += 1 - level
    await ClockCycles(dut.clk, 5)
    assert (rises, falls) == (want_rises, want_falls)


@cocotb.test()
async def q_follows_d_on_the_second_clock(dut):
    """Two flops in a row: a change on d reaches q on the second rising edge."""
    idle = int(dut.RESET_VAL.value)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.d.value = idle
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)
    await Timer(3, unit="ns")              # change d between clock edges
    dut.d.value = 1 - idle
    for edges in range(1, 5):
        await RisingEdge(dut.clk)
        await ReadOnly()
        if int(dut.q.value) != idle:
            break
    assert edges == 2, f"q followed d after {edges} clock edges"


@cocotb.test()
async def no_false_edge_out_of_reset(dut):
    """An input already sitting at its idle level must not look like an edge."""
    idle = int(dut.RESET_VAL.value)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.d.value = idle
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1
    for _ in range(10):
        await FallingEdge(dut.clk)
        await ReadOnly()
        assert dut.rise.value == 0 and dut.fall.value == 0


@pytest.mark.parametrize("reset_val", [0, 1])
def test_sync_edge(reset_val):
    run_unit("sync_edge", ["sync_edge.v"], "test_l4_sync_edge",
             parameters={"RESET_VAL": reset_val}, tag=f"_rv{reset_val}")
