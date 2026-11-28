"""Lesson 5: SPI receiver."""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly

from lcd_model import frame_bits, frame_value, random_rows, spi_send
from unit_runner import run_unit

CLK_NS = 10
HALF_SCK_NS = 33          # SCK period 66 ns = 6.6 clocks, deliberately not a whole number


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_NS, unit="ns").start())
    dut.sck.value = 0
    dut.mosi.value = 0
    dut.cs_n.value = 1    # idle: deselected
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 3)


def pins(dut):
    def set_pins(sck, mosi, cs_n):
        dut.sck.value = sck
        dut.mosi.value = mosi
        dut.cs_n.value = cs_n
    return set_pins


class LoadWatcher:
    """Records the value of `data` on every clock where `load` is high."""

    def __init__(self, dut):
        self.loads = []
        cocotb.start_soon(self._watch(dut))

    async def _watch(self, dut):
        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            if dut.load.value == 1:
                self.loads.append(int(dut.data.value))


@cocotb.test()
async def receives_a_frame(dut):
    await start(dut)
    watcher = LoadWatcher(dut)
    rows = random_rows(random.Random(5))
    await spi_send(pins(dut), frame_bits(rows), HALF_SCK_NS)
    await ClockCycles(dut.clk, 5)
    assert watcher.loads == [frame_value(rows)]


@cocotb.test()
async def receives_frames_back_to_back(dut):
    await start(dut)
    watcher = LoadWatcher(dut)
    rng = random.Random(6)
    sent = []
    for _ in range(5):
        rows = random_rows(rng)
        sent.append(frame_value(rows))
        await spi_send(pins(dut), frame_bits(rows), HALF_SCK_NS)
    await ClockCycles(dut.clk, 5)
    assert watcher.loads == sent


@cocotb.test()
async def rejects_wrong_lengths(dut):
    """47 or 49 bits is a broken frame: no load at all."""
    await start(dut)
    watcher = LoadWatcher(dut)
    bits = frame_bits(random_rows(random.Random(7)))
    await spi_send(pins(dut), bits[:47], HALF_SCK_NS)
    await spi_send(pins(dut), bits + [1], HALF_SCK_NS)
    await spi_send(pins(dut), [], HALF_SCK_NS)        # CS blip with no clocks
    await ClockCycles(dut.clk, 5)
    assert watcher.loads == []


def test_spi_rx():
    run_unit("spi_rx", ["sync_edge.v", "spi_rx.v"], "test_l5_spi_rx")
