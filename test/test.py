# SPDX-FileCopyrightText: © 2026 Joey Castillo
# SPDX-License-Identifier: CERN-OHL-P-2.0
"""Lessons 7 and 8: system tests through the real pins.

These only touch the tt_um_ ports, so the same file runs against RTL,
the Yosys netlist (SYNTH=yes) and the real gate-level netlist (GATES=yes).
"""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly

from lcd_model import Glass, frame_bits, random_rows, spi_send

CLK_NS = 30518                 # 32.768 kHz watch crystal
HALF_SCK_NS = 70_000           # SCK about 7 kHz: under clk/4
CLOCKS_PER_PHASE = 64
CLOCKS_PER_FRAME = 8 * CLOCKS_PER_PHASE


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_NS, unit="ns").start())
    dut.ena.value = 1
    dut.ui_in.value = 0b100    # CS_N high: deselected
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1


def spi_pins(dut):
    def set_pins(sck, mosi, cs_n):
        dut.ui_in.value = sck | (mosi << 1) | (cs_n << 2)
    return set_pins


async def send(dut, rows=None, bits=None):
    await ClockCycles(dut.clk, 1)  # step out of ReadOnly before driving pins
    if bits is None:
        bits = frame_bits(rows)
    await spi_send(spi_pins(dut), bits, HALF_SCK_NS)


def read_pins(dut):
    """Call in ReadOnly. Returns (com_out, com_oe, seg, uio_oe)."""
    uo = int(dut.uo_out.value)
    uio_out = int(dut.uio_out.value)
    uio_oe = int(dut.uio_oe.value)
    seg = uo | ((uio_out >> 4) << 8)
    return uio_out & 0xF, uio_oe & 0xF, seg, uio_oe


async def wait_for_frame_start(dut):
    """Wait until COM0 takes over from COM3. Returns in ReadOnly on that clock."""
    prev = None
    while True:
        await FallingEdge(dut.clk)
        await ReadOnly()
        com_oe = int(dut.uio_oe.value) & 0xF
        if prev == 0b1000 and com_oe == 0b0001:
            return
        prev = com_oe


async def watch(dut, frames):
    """Feed whole frames of pin activity into a Glass and return it."""
    await wait_for_frame_start(dut)
    glass = Glass()
    for n in range(frames * CLOCKS_PER_FRAME):
        if n:
            await FallingEdge(dut.clk)
            await ReadOnly()
        com_out, com_oe, seg, uio_oe = read_pins(dut)
        assert uio_oe >> 4 == 0xF, "SEG8..SEG11 must always be driven"
        assert com_oe in (1, 2, 4, 8), f"exactly one COM driven, got {com_oe:04b}"
        glass.sample(com_out, com_oe, seg)
    return glass


@cocotb.test()
async def pins_after_reset(dut):
    """Lesson 7: the pin contract, and a blank display out of reset."""
    await reset(dut)
    await wait_for_frame_start(dut)
    active = [0, 0, 0, 0]
    for _ in range(CLOCKS_PER_FRAME):
        await FallingEdge(dut.clk)
        await ReadOnly()
        _, com_oe, _, _ = read_pins(dut)
        active[com_oe.bit_length() - 1] += 1
    assert active == [2 * CLOCKS_PER_PHASE] * 4, f"clocks per COM: {active}"

    glass = await watch(dut, 1)
    assert glass.worst_dc() == 0
    assert glass.decode() == [0, 0, 0, 0], "display should be blank after reset"


@cocotb.test()
async def displays_what_you_send(dut):
    """Lesson 8: what goes in over SPI comes out on the glass."""
    await reset(dut)
    rng = random.Random(10)
    for _ in range(3):
        rows = random_rows(rng)
        await send(dut, rows)
        glass = await watch(dut, 1)
        assert glass.worst_dc() == 0
        assert glass.decode() == rows, f"sent {rows}, saw {glass.decode()}"


@cocotb.test()
async def no_dc_while_updating(dut):
    """Lesson 8: frames arriving at random moments never put DC on the glass."""
    await reset(dut)
    rng = random.Random(11)

    async def keep_sending():
        while True:
            await send(dut, random_rows(rng))
            await ClockCycles(dut.clk, rng.randint(0, 300))

    sender = cocotb.start_soon(keep_sending())
    glass = await watch(dut, 8)
    sender.cancel()
    assert glass.worst_dc() == 0, f"worst DC {glass.worst_dc()} (normalized to VDD)"


@cocotb.test()
async def ignores_broken_frames(dut):
    """Lesson 8: a frame with the wrong bit count leaves the display alone."""
    await reset(dut)
    rng = random.Random(12)
    good = random_rows(rng)
    await send(dut, good)
    bad = frame_bits(random_rows(rng))
    await send(dut, bits=bad[:47])
    await send(dut, bits=bad + [0])
    glass = await watch(dut, 1)
    assert glass.decode() == good
