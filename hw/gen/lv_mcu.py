"""LV sheet 1: 12 V input, buck to 4 V, LDO to 3.3 V, STM32F103CB with its 8 MHz oscillator, SWD.

Signals to the LV I/O sheet leave on global labels.
"""
from blocks import Clock, embed, supply
from kit import BIG, XH, Board, Text, g, texts_right
from kicad_blocks import LEFT
from kicad_blocks.parts import library_part
from mcu import boot_reset, supplies

MCU = "MCU_ST_STM32F1:STM32F103CBTx"
MCU_FP = "Package_QFP:LQFP-48_7x7mm_P0.5mm"
LEFT_OUT = (("21", "TMP_SCL", "bidirectional"), ("22", "TMP_SDA", "bidirectional"), ("25", "DAC_SYNC", "output"),
            ("26", "DAC_SCLK", "output"), ("27", "DAC_RST", "output"), ("28", "DAC_DIN", "output"))
RIGHT_OUT = (("29", "COIL_DRV", "output"), ("31", "OPT_RX", "input"), ("32", "CAN_RX", "input"), ("33", "CAN_TX", "output"))


def power_in(b: Board) -> None:
    """J201 (JST XH), reverse-polarity Schottky, TVS, onto +12V."""
    line, gy = 30.48, 45.72
    b.ic("Connector_Generic:Conn_01x02", "J201", "12V in", 15.24, line, XH.format(2), mirror=True,
         texts={"Reference": Text(15.24, line - 5.08, BIG), "Value": Text(15.24, line + 6.35, 0.635)})
    d = library_part("PMEG4010EH", "schottky")
    b.part(d, "D201", 30.48, line, 180, {"Reference": Text(30.48, line - 3.3, BIG), "Value": Text(30.48, line + 2.54)})
    b.wire(b.p("J201", "1"), b.p("D201", "2"))
    b.net("J201_12V", (20.96, line))
    tvs = library_part("SMAJ13A", "tvs")
    b.part(tvs, "D202", 40.64, line + 6.35, 270, texts_right(42.67, line + 5.72, ("Value",)))
    b.wire(b.p("D201", "1"), (45.72, line))
    b.wire(b.p("D202", "1"), (40.64, line))
    b.ground_at(b.p("D202", "2"), gy)
    b.to("J201", "2", (22.86, gy))
    b.symbol_at("GND", (22.86, gy))
    b.wire((45.72, line), (45.72, line - 2.54))
    b.symbol_at("+12V", (45.72, line - 2.54))
    b.flag((35.56, line - 2.54), (35.56, line))
    b.wire((30.48, gy - 2.54), (30.48, gy))
    b.symbol_at("GND", (30.48, gy))
    b.flag((30.48, gy - 5.08), (30.48, gy - 2.54))


def mcu(b: Board) -> None:
    """STM32F103CB with supplies, BOOT0, NRST, oscillator on PD0, SWD and the global labels."""
    x, y = 139.7, 127.0
    b.ic(MCU, "U202", "STM32F103CBT6", x, y, MCU_FP,
         texts={"Reference": Text(160.02, 83.82, BIG, LEFT), "Value": Text(160.02, 86.11, BIG, LEFT)})
    supplies(b, "U202", "+3V3", 76.2, (96.52, 104.14, 111.76, 119.38), 86.36, 231)
    boot_reset(b, "U202", 231, 235, "GND", text_left=True)
    # 8 MHz oscillator into OSC_IN (PD0), its output row below the unused pins
    osc = Clock(mpn="ASE-8.000MHZ-E-T", ref_x=201, ref_r=232, ref_c=236, out_net="U202_OSC_IN", r_case="0603")
    labels = embed(Board(type(b.s)("probe", "IsoTherm", "/p", 900)), osc, 0, 0)
    lx, ly = labels["U202_OSC_IN"]
    row = 119.38
    at = embed(b, osc, g(116.84 - 10.16 - lx - 0.0), g(row - ly))["U202_OSC_IN"]
    b.wire(at, (119.38, row), (119.38, b.p("U202", "5")[1]), b.p("U202", "5"))
    for pin, name, shape in LEFT_OUT:
        px, py = b.p("U202", pin)
        b.wire((px, py), (px - 2.54, py))
        b.s.port(name, "global", px - 2.54, py, output=False, shape=shape)
    for pin, name, shape in RIGHT_OUT:
        px, py = b.p("U202", pin)
        b.wire((px, py), (px + 2.54, py))
        b.s.port(name, "global", px + 2.54, py, output=True, shape=shape)
    b.ic("Connector_Generic:Conn_01x04", "J202", "SWD", 185.42, y, XH.format(4),
         texts={"Reference": Text(187.96, y - 1.27, BIG, LEFT), "Value": Text(187.96, y + 1.27, 0.635, LEFT)})
    b.rail("J202", "1", "+3V3")
    b.rail("J202", "4", "GND")
    b.wire(b.p("U202", "34"), b.p("J202", "2"))
    b.wire(b.p("U202", "37"), b.p("J202", "3"))
    b.net("U202_SWDIO", (162.56, b.p("J202", "2")[1]))
    b.net("U202_SWCLK", (162.56, b.p("J202", "3")[1]))
    b.nc("U202", "6", "2", "3", "4", "18", "19", "20", "39", "40", "41", "42", "43", "45", "46",
         "10", "11", "12", "13", "14", "15", "16", "17", "30", "38")


def build(b: Board) -> None:
    """The whole sheet."""
    power_in(b)
    buck, ldo = supply("LV", 211)
    embed(b, buck, g(58.42), g(10.16))
    embed(b, ldo, g(170.18), g(10.16))
    b.flag_rail("+4V", (g(170.18), g(53.34)))
    mcu(b)
