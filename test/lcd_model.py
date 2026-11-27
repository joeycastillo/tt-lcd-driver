"""Python models shared by the unit tests and the system test.

Nothing here touches the design. It describes the outside world:
the LCD glass the pins drive, and the microcontroller that sends frames.
"""
import math
import random

from cocotb.triggers import Timer

VDD = 1.0                      # normalized; real glass runs at about 3 V
V_ON = math.sqrt(7 / 16)       # ideal RMS of an ON segment, 1/4 duty, 1/2 bias
V_OFF = math.sqrt(3 / 16)      # ideal RMS of an OFF segment


# ---------------------------------------------------------------------------
# The glass
# ---------------------------------------------------------------------------

def pin_voltages(com_out, com_oe, seg):
    """Turn pin states into voltages.

    A COM with its output enable off is held at VDD/2 by the external divider.
    """
    vcom = []
    for k in range(4):
        if (com_oe >> k) & 1:
            vcom.append(VDD if (com_out >> k) & 1 else 0.0)
        else:
            vcom.append(VDD / 2)
    vseg = [VDD if (seg >> i) & 1 else 0.0 for i in range(12)]
    return vcom, vseg


class Glass:
    """Integrates the voltage across each of the 48 segments.

    A segment is the overlap of COM k and SEG i. The liquid crystal responds
    to the RMS of V(SEG i) - V(COM k), and any DC average slowly destroys it.
    """

    def __init__(self):
        self.samples = 0
        self.total = [[0.0] * 12 for _ in range(4)]
        self.squares = [[0.0] * 12 for _ in range(4)]

    def sample(self, com_out, com_oe, seg):
        vcom, vseg = pin_voltages(com_out, com_oe, seg)
        for k in range(4):
            for i in range(12):
                v = vseg[i] - vcom[k]
                self.total[k][i] += v
                self.squares[k][i] += v * v
        self.samples += 1

    def dc(self, k, i):
        return self.total[k][i] / self.samples

    def rms(self, k, i):
        return math.sqrt(self.squares[k][i] / self.samples)

    def worst_dc(self):
        return max(abs(self.dc(k, i)) for k in range(4) for i in range(12))

    def decode(self):
        """What a person would see: 1 where a segment is dark."""
        threshold = (V_ON + V_OFF) / 2
        return [
            sum((1 << i) for i in range(12) if self.rms(k, i) > threshold)
            for k in range(4)
        ]


# ---------------------------------------------------------------------------
# Frames and the microcontroller side of SPI
# ---------------------------------------------------------------------------

def random_rows(rng=random):
    """Four 12-bit rows: rows[k] holds SEG11..SEG0 for COM k."""
    return [rng.getrandbits(12) for _ in range(4)]


def frame_bits(rows):
    """48 bits, MSB first: COM3 SEG11 goes first, COM0 SEG0 goes last."""
    frame = (rows[3] << 36) | (rows[2] << 24) | (rows[1] << 12) | rows[0]
    return [(frame >> (47 - n)) & 1 for n in range(48)]


def frame_value(rows):
    return (rows[3] << 36) | (rows[2] << 24) | (rows[1] << 12) | rows[0]


async def spi_send(set_pins, bits, half_period_ns):
    """Bit-bang SPI mode 0, the way a microcontroller would.

    set_pins(sck, mosi, cs_n) drives the three wires.
    MOSI changes while SCK is low; the receiver samples on SCK rising.
    """
    set_pins(0, 0, 0)                           # select
    await Timer(half_period_ns, unit="ns")
    for b in bits:
        set_pins(0, b, 0)                       # set up data
        await Timer(half_period_ns, unit="ns")
        set_pins(1, b, 0)                       # rising edge: sampled here
        await Timer(half_period_ns, unit="ns")
    set_pins(0, 0, 0)
    await Timer(half_period_ns, unit="ns")
    set_pins(0, 0, 1)                           # deselect: frame ends
    await Timer(half_period_ns, unit="ns")
