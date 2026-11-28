"""Lesson 6: frame buffer."""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly

from lcd_model import frame_value, random_rows
from unit_runner import run_unit

CLOCKS_PER_PHASE = 6


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.load.value = 0
    dut.data.value = 0
    dut.tick.value = 0
    dut.com.value = 0
    dut.pol.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1


async def run_phase(dut, phase, on_clock=None):
    """Play the sequencer's part for one phase: hold com/pol, tick on the last clock.

    on_clock(n) runs at each falling edge, so a test can poke `load` mid-phase.
    Returns the values `row` showed during the phase.
    """
    seen = set()
    for n in range(CLOCKS_PER_PHASE):
        await FallingEdge(dut.clk)
        dut.com.value = phase >> 1
        dut.pol.value = phase & 1
        dut.tick.value = 1 if n == CLOCKS_PER_PHASE - 1 else 0
        dut.load.value = 0
        if on_clock:
            on_clock(n)
        await ReadOnly()
        seen.add(str(dut.row.value))
    return seen


def as_row_strings(value):
    return {format(value, "012b")}


@cocotb.test()
async def rows_follow_the_com(dut):
    """Every COM gets its own row, including the wrap from COM3 back to COM0."""
    await start(dut)
    rows = random_rows(random.Random(8))

    def load_frame(n):
        if n == 1:
            dut.data.value = frame_value(rows)
            dut.load.value = 1

    await run_phase(dut, 0, load_frame)    # load during COM0's pair
    await run_phase(dut, 1)
    for _ in range(2):                      # two full frames
        for phase in range(8):
            seen = await run_phase(dut, (phase + 2) % 8)
            com = ((phase + 2) % 8) >> 1
            assert seen == as_row_strings(rows[com]), f"COM{com}: saw {seen}"


@cocotb.test()
async def no_change_in_the_middle_of_a_pair(dut):
    """A load mid-pair shows up at the next pair, never between pol=0 and pol=1."""
    await start(dut)
    rng = random.Random(9)
    old, new = random_rows(rng), random_rows(rng)

    def load(rows):
        def poke(n):
            if n == 2:
                dut.data.value = frame_value(rows)
                dut.load.value = 1
        return poke

    await run_phase(dut, 0, load(old))
    for phase in range(1, 8):
        await run_phase(dut, phase)
    # Now in COM0's pair, showing `old`. Load `new` during its pol=0 half.
    seen0 = await run_phase(dut, 0, load(new))
    seen1 = await run_phase(dut, 1)
    assert seen0 == seen1 == as_row_strings(old[0]), "row changed inside the pair"
    seen2 = await run_phase(dut, 2)
    assert seen2 == as_row_strings(new[1]), "new frame should start at COM1"


def test_frame_buffer():
    run_unit("frame_buffer", ["frame_buffer.v"], "test_l6_frame_buffer")
