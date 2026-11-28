"""Lesson 3: output stage, checked against a model of the glass."""
import random

import cocotb
from cocotb.triggers import Timer

from lcd_model import V_OFF, V_ON, Glass, random_rows
from unit_runner import run_unit


async def drive(dut, com, pol, row):
    dut.com.value = com
    dut.pol.value = pol
    dut.row.value = row
    await Timer(1, unit="ns")              # combinational: just let it settle
    return int(dut.com_out.value), int(dut.com_oe.value), int(dut.seg.value)


@cocotb.test()
async def one_com_driven_at_a_time(dut):
    for com in range(4):
        for pol in range(2):
            com_out, com_oe, seg = await drive(dut, com, pol, 0)
            assert com_oe == 1 << com, f"com={com}: com_oe={com_oe:04b}"
            assert ((com_out >> com) & 1) == pol, "active COM must sit at pol"


@cocotb.test()
async def segments_oppose_or_match_the_com(dut):
    row = 0b1010_0110_0011
    for pol in range(2):
        _, _, seg = await drive(dut, 2, pol, row)
        expected = row if pol == 0 else row ^ 0xFFF
        assert seg == expected, f"pol={pol}: seg={seg:012b}"


@cocotb.test()
async def glass_sees_no_dc_and_the_right_rms(dut):
    """Run whole frames into the glass model for random patterns."""
    rng = random.Random(1)
    for trial in range(20):
        rows = random_rows(rng)
        glass = Glass()
        for phase in range(8):
            com, pol = phase >> 1, phase & 1
            glass.sample(*await drive(dut, com, pol, rows[com]))
        assert glass.worst_dc() == 0, f"DC on the glass: {glass.worst_dc()}"
        for k in range(4):
            for i in range(12):
                want = V_ON if (rows[k] >> i) & 1 else V_OFF
                assert abs(glass.rms(k, i) - want) < 1e-9, f"COM{k} SEG{i}"
        assert glass.decode() == rows


def test_lcd_out():
    run_unit("lcd_out", ["lcd_out.v"], "test_l3_lcd_out")
