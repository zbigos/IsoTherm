"""HV sheet: rod secondary and rectifier, buck and LDO, MAX31856 front end, STM32L011, IR LED, SWD.

Everything here floats at the thermocouple's potential; its ground is GND_HV.
"""
from blocks import embed, supply
from mcu import boot_reset, supplies
from kit import BIG, XH, Board, Text, g, texts_right
from kicad_blocks import LEFT, cap, resistor
from kicad_blocks.parts import library_part
from kicad_blocks.symbols import gigalib_symbol

HV = "GND_HV"
MCU = "MCU_ST_STM32F1:STM32F103CBTx"
MCU_FP = "Package_QFP:LQFP-48_7x7mm_P0.5mm"
R0603 = "0603"


def rectifier(b: Board) -> None:
    """T1 secondary, tuning cap, BAS316 bridge, 15 V clamp onto +VRAW_HV."""
    gy = 63.5                                            # GND line
    b.ic("IsoTherm:RodTransformer", "T1", "RodTransformer_100mm", 25.4, 40.64, "IsoTherm:RodTransformer_100mm", unit=2,
         texts={"Reference": Text(20.32, 39.37, BIG, ("right",)), "Value": Text(20.32, 41.91, 0.635, ("right",))})
    b.cap(cap("GRM2195C1H153JA01D"), 101, 35.56, 40.64)
    d = library_part("BAS316", "switching")
    for ref, x, y in (("D101", 48.26, 25.4), ("D103", 48.26, 40.64), ("D102", 60.96, 40.64), ("D104", 60.96, 55.88)):
        b.part(d, ref, x, y, 270, texts_right(x + 2.03, y - 0.64, ("Value",)))
    # AC1 at y 33.02, AC2 at y 48.26
    b.to("T1", "3", (25.4, 33.02), (48.26, 33.02), d=3.81)
    b.join(b.p("C101", "1"), (35.56, 33.02))
    b.wire(b.p("D101", "2"), (48.26, 33.02), b.p("D103", "1"))
    b.s.junction(48.26, 33.02)
    b.to("T1", "4", (25.4, 48.26), (60.96, 48.26), d=3.81)
    b.join(b.p("C101", "2"), (35.56, 48.26))
    b.wire(b.p("D102", "2"), (60.96, 48.26), b.p("D104", "1"))
    b.s.junction(60.96, 48.26)
    b.net("T1_AC1", (37.47, 33.02))
    b.net("T1_AC2", (37.47, 48.26))
    for ref in ("D103", "D104"):
        b.ground_at(b.p(ref, "2"), gy)
    # +VRAW_HV line at y 17.78
    z = library_part("BZX384-C15", "zener")
    b.part(z, "D105", 73.66, 25.4, 270, texts_right(75.69, 24.76, ("Value",)))
    top = 17.78
    b.wire(b.p("D101", "1"), (48.26, top), (81.28, top))
    for x, ref in ((60.96, "D102"), (73.66, "D105")):
        b.wire(b.p(ref, "1"), (x, top))
        b.s.junction(x, top)
    b.ground_at(b.p("D105", "2"), gy)
    b.wire((67.31, top), (67.31, 15.24))
    b.s.junction(67.31, top)
    b.symbol_at("+VRAW_HV", (67.31, 15.24))
    b.flag((81.28, 15.24), (81.28, top))
    b.wire((86.36, 60.96), (86.36, gy))
    b.symbol_at(HV, (86.36, gy))
    b.flag((86.36, 58.42), (86.36, 60.96))
    b.note("D105 takes the no-load overshoot: check its temperature on first power-up.", (22.86, 72.39))


def front_end(b: Board) -> None:
    """Type K input, RC filter, MAX31856 with its supplies."""
    b.ic("IsoTherm:TypeK_Socket", "J101", "TC in", 20.32, 114.3, "IsoTherm:TypeK_Miniature_Socket_PCB", mirror=True,
         texts={"Reference": Text(20.32, 109.22, BIG), "Value": Text(20.32, 121.29, 0.635)})
    kp, kn = 109.22, 121.92                                 # K+ and K- lines
    b.to("J101", "1", (27.94, kp), (35.56, kp))
    b.to("J101", "2", (30.48, 116.84), (30.48, kn), (35.56, kn))
    r100 = resistor("100", R0603)
    b.res_flat(r100, 101, 38.1, kp)
    b.res_flat(r100, 102, 38.1, kn)
    b.cap(cap("GRM188R72A104KA35D"), 105, 50.8, 115.57)
    c10n = cap("GRM1885C1H103JA01D")
    b.s.cap(c10n, 104, 58.42, 102.87)                      # K+ to GND_HV, upwards
    b._register("C104", gigalib_symbol(c10n.symbol), 58.42, 102.87, 270, False, 1)
    b.cap(c10n, 106, 58.42, 128.27)
    b.ic("Sensor_Temperature:MAX31856", "U102", "MAX31856", 88.9, 116.84, "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
         texts={"Reference": Text(93.98, 137.16, BIG, LEFT), "Value": Text(93.98, 139.45, BIG, LEFT)})
    b.wire(b.p("R101", "1"), (73.66, kp), b.out("U102", "4"), b.p("U102", "4"))
    b.join(b.p("C105", "1"), (50.8, kp))
    b.join(b.p("C104", "2"), (58.42, kp))
    b.wire(b.p("R102", "1"), (71.12, kn), (71.12, 116.84), b.out("U102", "3"), b.p("U102", "3"))
    b.join(b.p("C105", "2"), (50.8, kn))
    b.join(b.p("C106", "1"), (58.42, kn))
    b.to("U102", "2", (73.66, 116.84))
    b.s.junction(*b.out("U102", "3"))
    b.wire(b.p("C104", "1"), (58.42, 97.79))
    b.s.rail(HV, 58.42, 97.79, rot=180)
    b.ground_at(b.p("C106", "2"), 137.16)
    b.net("U102_TP", (60.96, kp))
    b.net("U102_TN", (60.96, kn))
    b.net("J101_KP", (28.58, kp))
    b.net("J101_KN", (31.12, kn))
    # supplies: caps left of the pins on the wire that joins them, one +3V3_HV
    j = 81.28
    b.wire(b.p("U102", "8"), (91.44, j), (60.96, j))
    b.wire(b.p("U102", "5"), (86.36, j))
    b.s.junction(86.36, j)
    for ref, x in ((107, 66.04), (108, 73.66)):
        b.cap(cap("GRM188R72A104KA35D"), ref, x, j + 5.08)
        b.wire((x, j), b.p(f"C{ref}", "1"))
        b.s.junction(x, j)
        b.ground_at(b.p(f"C{ref}", "2"), 93.98)
    b.wire((60.96, j), (60.96, j - 2.54))
    b.symbol_at("+3V3_HV", (60.96, j - 2.54))
    b.to("U102", "1", (86.36, 137.16), (91.44, 137.16), b.out("U102", "14"), b.p("U102", "14"))
    b.wire((88.9, 137.16), (88.9, 139.7))
    b.symbol_at(HV, (88.9, 139.7))
    b.nc("U102", "6", "7", "13")


def mcu(b: Board) -> None:
    """STM32F103CB (mirrored: SPI1 faces the MAX31856), IR LED on USART2 TX, BOOT0 and NRST, SWD."""
    x, y = 152.4, 139.7
    b.ic(MCU, "U103", "STM32F103CBT6", x, y, MCU_FP, mirror=True,
         texts={"Reference": Text(180.34, 97.79, BIG, ("right",)), "Value": Text(180.34, 100.08, BIG, ("right",))})
    for mpin, upin, name in (("14", "9", "U102_CS"), ("15", "10", "U102_SCK"), ("16", "11", "U102_SDO"),
                             ("17", "12", "U102_SDI")):
        b.wire(b.p("U102", upin), b.p("U103", mpin))
        b.net(name, (b.p("U102", upin)[0] + 2.54, b.p("U102", upin)[1]))
    supplies(b, "U103", "+3V3_HV", 83.82, (116.84, 124.46, 132.08, 139.7), 93.98, 131)
    # IR LED: lit while USART2 TX (PA2) is low, dark when the line idles
    ly = b.p("U103", "12")[1]
    b.ic("IsoTherm:OptoLink", "U1", "OptoLink_TSAL6200_BPW85C", 123.19, ly, "IsoTherm:OptoLink_TSAL6200_BPW85C_100mm", 180,
         unit=1, texts={"Reference": Text(123.19, ly - 4.32, BIG), "Value": Text(123.19, ly + 2.79, 0.635)})
    b.wire(b.p("U1", "2"), b.p("U103", "12"))
    b.res_flat(resistor("1k", R0603), 103, 111.76, ly)
    b.wire(b.p("R103", "1"), b.p("U1", "1"))
    b.rail("R103", "2", "+3V3_HV")
    b.net("U103_TX", (128.27, ly))
    b.net("U103_LED", (114.94, ly))
    boot_reset(b, "U103", 104, 135, HV)
    # SWD on a JST XH, mirrored so its pins face the MCU: 1 +3V3, 2 SWDIO, 3 SWCLK, 4 GND
    b.ic("Connector_Generic:Conn_01x04", "J102", "SWD", 119.38, y, XH.format(4), mirror=True,
         texts={"Reference": Text(119.38, y - 6.35, BIG), "Value": Text(119.38, y + 8.89, 0.635)})
    b.rail("J102", "1", "+3V3_HV")
    b.rail("J102", "4", HV)
    b.wire(b.p("J102", "2"), b.p("U103", "34"))
    b.wire(b.p("J102", "3"), b.p("U103", "37"))
    b.net("U103_SWDIO", (125.73, b.p("J102", "2")[1]))
    b.net("U103_SWCLK", (125.73, b.p("J102", "3")[1]))
    b.nc("U103", "10", "11", "13", "29", "30", "31", "32", "33", "38", "2", "3", "4", "5", "6", "18", "19", "20",
         "39", "40", "41", "42", "43", "45", "46", "21", "22", "25", "26", "27", "28")


def bond(b: Board) -> None:
    """GND_HV to the HV conductor: a ring-lug pad and 8 x VR37 120k (960k, 8 x 3.5 kV)."""
    x, top, pitch = 254.0, 76.2, 10.16
    b.ic("Mechanical:MountingHole_Pad", "H101", "HV bond", x, top - 12.7, "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
         texts={"Reference": Text(x + 2.54, top - 13.97, BIG, ("left",)), "Value": Text(x + 2.54, top - 11.43, 0.635, ("left",))})
    r = resistor("VR37000001203FA100", "axial")
    for i in range(8):
        b.res(r, 141 + i, x, top + i * pitch, rot=0)
    b.wire(b.p("H101", "1"), b.p("R141", "1"))
    for i in range(7):
        b.wire(b.p(f"R{141 + i}", "2"), b.p(f"R{142 + i}", "1"))
    b.s.upright("HV_BOND", x, top - 5.08)
    b.ground_at(b.p("R148", "2"), top + 7 * pitch + 5.08)
    b.note("Bond lead to the HV conductor next to the thermocouple.", (198.12, 149.86))
    b.note("R141-R148 stand off a 28 kV step; steady state they carry nA.", (198.12, 152.4))


def build(b: Board) -> None:
    """The whole HV sheet."""
    rectifier(b)
    buck, ldo = supply("HV", 111)
    embed(b, buck, g(95.25), g(12.7))
    embed(b, ldo, g(203.2), g(12.7))
    b.flag_rail("+4V_HV", (g(203.2), g(55.88)))
    front_end(b)
    mcu(b)
    bond(b)
    b.note("The shield box around this board connects to GND_HV, the K- potential.", (22.86, 167.64))
