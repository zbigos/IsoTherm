"""LV sheet 2: DAC8565 driving the fake type K output, TMP117 at that socket, coil driver and T1 primary,
optical receiver, CAN. Signals from the MCU sheet arrive on global labels."""
from kit import BIG, XH, Board, Text, texts_right
from kicad_blocks import LEFT, cap, resistor

R = "0603"
C100N = "GRM188R72A104KA35D"


def glabel(b: Board, name: str, shape: str, pin: tuple[float, float], x: float) -> None:
    """Global label at the left end of a straight wire into a left-facing pin."""
    b.wire((x, pin[1]), pin)
    b.s.port(name, "global", x, pin[1], output=False, shape=shape)


def dac(b: Board) -> None:
    """DAC8565, its ties, and the two outputs into a 4k42/100R divider pair: about 55 mV full scale."""
    b.ic("Analog_DAC:DAC8565", "U301", "DAC8565IAPW", 68.58, 55.88, "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
         texts={"Reference": Text(71.12, 80.01, BIG, LEFT), "Value": Text(71.12, 82.3, BIG, LEFT)})
    j = 27.94
    b.wire(b.p("U301", "12"), (71.12, j), (33.02, j))
    b.wire(b.p("U301", "4"), (66.04, j))
    for ref, x in ((302, 38.1), (303, 45.72)):
        b.cap(cap(C100N), ref, x, j + 5.08)
        b.wire((x, j), b.p(f"C{ref}", "1"))
        b.ground_at(b.p(f"C{ref}", "2"), 38.1)
    b.wire((33.02, j), (33.02, j - 2.54))
    b.symbol_at("+3V3", (33.02, j - 2.54))
    b.rail("U301", "16", "+3V3")                                 # LDAC high: load with the LD bits
    for pin, name in (("9", "DAC_SYNC"), ("10", "DAC_SCLK"), ("11", "DAC_DIN"), ("13", "DAC_RST")):
        glabel(b, name, "input", b.p("U301", pin), 53.34)
    # VREFL, RSTSEL and ENABLE share one GND; the DAC_RST wire crosses their wire without a junction
    bus = 54.61
    b.wire(b.p("U301", "5"), (bus, 58.42), (bus, 71.12))
    for pin in ("14", "15"):
        b.wire(b.p("U301", pin), (bus, b.p("U301", pin)[1]))
    b.symbol_at("GND", (bus, 71.12))
    b.wire(b.p("U301", "3"), (22.86, 55.88))                     # internal 2.5 V reference out
    b.cap(cap("GRM188R71E224KA88D"), 301, 22.86, 60.96)
    b.wire((22.86, 55.88), b.p("C301", "1"))
    b.ground_at(b.p("C301", "2"), 68.58)
    b.ground_at(b.p("U301", "6"), 76.2)
    b.nc("U301", "7", "8")
    # outputs: K+ on the upper line, K- on the lower one
    kp, kn = 43.18, 55.88
    r442, r100 = resistor("4k42", R), resistor("100", R)
    b.res_flat(r442, 301, 91.44, kp)
    b.to("U301", "1", b.p("R301", "2"), d=2.54)
    b.res_flat(r442, 303, 91.44, kn)
    b.to("U301", "2", (83.82, kn), b.p("R303", "2"))
    b.res(r100, 302, 101.6, kp - 7.62)                           # K+ shunt, GND upwards
    b.wire(b.p("R302", "2"), (101.6, kp))
    b.wire(b.p("R302", "1"), (101.6, kp - 12.7))
    b.s.rail("GND", 101.6, kp - 12.7, rot=180)
    b.res(r100, 304, 101.6, kn + 7.62)
    b.wire((101.6, kn), b.p("R304", "1"))
    b.ground_at(b.p("R304", "2"), kn + 15.24)
    b.cap(cap(C100N), 304, 111.76, 49.53)
    b.wire((111.76, kp), b.p("C304", "1"))
    b.wire(b.p("C304", "2"), (111.76, kn))
    b.ic("IsoTherm:TypeK_Socket", "J301", "Fake K out", 139.7, 50.8, "IsoTherm:TypeK_Miniature_Socket_PCB",
         texts={"Reference": Text(139.7, 45.72, BIG), "Value": Text(139.7, 57.79, 0.635)})
    b.wire(b.p("R301", "1"), (127.0, kp), (127.0, 50.8), b.p("J301", "1"))
    b.wire(b.p("R303", "1"), (129.54, kn), (129.54, 53.34), b.p("J301", "2"))
    b.net("U301_KP", (113.03, kp))
    b.net("U301_OUTA", (81.91, kp))
    b.s.upright("U301_OUTB", 83.82, 54.61)
    b.net("U301_VREF", (36.83, 55.88))
    b.net("U301_KN", (113.03, kn))
    b.note("Place U302 against J301: it measures the cold junction.", (118.11, 66.04))


def tmp117(b: Board) -> None:
    """TMP117 with its I2C pull-ups; address pin to GND (0x48)."""
    b.ic("Sensor_Temperature:TMP117xxDRV", "U302", "TMP117AIDRVR", 213.36, 50.8,
         "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
         texts={"Reference": Text(215.9, 64.77, BIG, LEFT), "Value": Text(215.9, 67.06, BIG, LEFT)})
    glabel(b, "TMP_SDA", "bidirectional", b.p("U302", "6"), 190.5)
    glabel(b, "TMP_SCL", "bidirectional", b.p("U302", "1"), 165.1)
    r47 = resistor("4k7", R)
    for ref, x, row in ((306, 198.12, 45.72), (305, 175.26, 48.26)):
        b.res(r47, ref, x, row - 7.62, text_left=True)
        b.wire(b.p(f"R{ref}", "2"), (x, row))
        b.rail(f"R{ref}", "1", "+3V3")
    b.to("U302", "5", (213.36, 35.56), (228.60, 35.56))
    b.cap(cap(C100N), 305, 228.6, 40.64)
    b.wire((228.60, 35.56), b.p("C305", "1"))
    b.ground_at(b.p("C305", "2"), 45.72)
    b.wire((213.36, 35.56), (213.36, 33.02))
    b.symbol_at("+3V3", (213.36, 33.02))
    b.to("U302", "4", (200.66, 53.34), (200.66, 55.88))
    b.symbol_at("GND", (200.66, 55.88))
    b.ground_at(b.p("U302", "2"), 63.5)
    b.nc("U302", "3")


def coil(b: Board) -> None:
    """MCP1416 from +12V drives the T1 primary through the 15 nF series-resonance capacitor."""
    b.ic("Driver_FET:MCP1416", "U303", "MCP1416T-E/OT", 45.72, 121.92, "Package_TO_SOT_SMD:SOT-23-5",
         texts={"Reference": Text(48.26, 133.35, BIG, LEFT), "Value": Text(48.26, 135.64, BIG, LEFT)})
    glabel(b, "COIL_DRV", "input", b.p("U303", "3"), 20.32)
    b.res(resistor("10k", R), 307, 30.48, 127.0)
    b.wire((30.48, 121.92), b.p("R307", "1"))
    b.ground_at(b.p("R307", "2"), 134.62)
    b.wire(b.p("U303", "2"), (45.72, 99.06), (33.02, 99.06))
    b.cap(cap("GRM219R71E105KA88D"), 306, 38.1, 104.14)
    b.wire((38.1, 99.06), b.p("C306", "1"))
    b.ground_at(b.p("C306", "2"), 111.76)
    b.wire((33.02, 99.06), (33.02, 96.52))
    b.symbol_at("+12V", (33.02, 96.52))
    b.ground_at(b.p("U303", "4"), 134.62)
    b.nc("U303", "1")
    b.cap_flat(cap("GRM2195C1H153JA01D"), 307, 63.5, 121.92)
    b.wire(b.p("U303", "5"), b.p("C307", "2"))
    b.ic("IsoTherm:RodTransformer", "T1", "RodTransformer_100mm", 76.2, 128.27, "IsoTherm:RodTransformer_100mm", unit=1,
         texts={"Reference": Text(80.01, 127.0, BIG, LEFT), "Value": Text(80.01, 129.29, 0.635, LEFT)})
    b.wire(b.p("C307", "1"), (76.2, 121.92), b.p("T1", "1"))
    b.ground_at(b.p("T1", "2"), 137.16)
    b.net("U303_OUT", (55.88 + 1.27, 121.92 - 0.0))
    b.net("T1_PRI", (67.31, 121.92))


def receiver(b: Board) -> None:
    """BPW85C phototransistor with its pull-up: OPT_RX idles high while the LED is dark."""
    b.ic("IsoTherm:OptoLink", "U1", "OptoLink_TSAL6200_BPW85C", 111.76, 127.0, "IsoTherm:OptoLink_TSAL6200_BPW85C_100mm",
         unit=2, texts={"Reference": Text(106.68, 125.73, BIG, ("right",)), "Value": Text(106.68, 128.02, 0.635, ("right",))})
    b.res(resistor("4k7", R), 308, 114.3, 111.76, text_left=True)
    b.wire(b.p("U1", "3"), (114.3, 116.84), b.p("R308", "2"))
    b.rail("R308", "1", "+3V3")
    b.wire((114.3, 116.84), (124.46, 116.84))
    b.s.port("OPT_RX", "global", 124.46, 116.84, output=True, shape="output")
    b.ground_at(b.p("U1", "4"), 137.16)


def can(b: Board) -> None:
    """TCAN330 in normal mode, 120R termination (fit only at a bus end), JST XH: CANH, CANL, GND."""
    b.ic("Interface_CAN_LIN:TCAN330", "U304", "TCAN330DR", 165.1, 127.0, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
         texts={"Reference": Text(167.64, 140.97, BIG, LEFT), "Value": Text(167.64, 143.26, BIG, LEFT)})
    glabel(b, "CAN_TX", "input", b.p("U304", "1"), 139.7)
    glabel(b, "CAN_RX", "output", b.p("U304", "4"), 142.24)
    b.wire(b.p("U304", "5"), (149.86, 129.54), (149.86, 134.62))
    b.wire(b.p("U304", "8"), (149.86, 132.08))
    b.symbol_at("GND", (149.86, 134.62))
    b.wire(b.p("U304", "3"), (165.1, 104.14), (185.42, 104.14))
    b.cap(cap(C100N), 308, 185.42, 109.22)
    b.wire((185.42, 104.14), b.p("C308", "1"))
    b.ground_at(b.p("C308", "2"), 114.3)
    b.wire((165.1, 104.14), (165.1, 101.6))
    b.symbol_at("+3V3", (165.1, 101.6))
    b.ground_at(b.p("U304", "2"), 139.7)
    b.res(resistor("120", R), 309, 190.5, 127.0, text_left=True)
    b.ic("Connector_Generic:Conn_01x03", "J302", "CAN", 205.74, 127.0, XH.format(3),
         texts={"Reference": Text(208.28, 125.73, BIG, LEFT), "Value": Text(208.28, 128.27, 0.635, LEFT)})
    # termination across the pair, entered from above and below so its pins leave straight
    b.wire(b.p("U304", "7"), (187.96, 124.46), (187.96, 121.92), (198.12, 121.92), (198.12, 124.46), b.p("J302", "1"))
    b.wire(b.p("R309", "1"), (190.5, 121.92))
    b.wire(b.p("U304", "6"), (187.96, 129.54), (187.96, 132.08), (195.58, 132.08), (195.58, 127.0), b.p("J302", "2"))
    b.wire(b.p("R309", "2"), (190.5, 132.08))
    b.rail("J302", "3", "GND")
    b.net("CANH", (179.07, 124.46))
    b.net("CANL", (179.07, 129.54))


def build(b: Board) -> None:
    """The whole sheet."""
    dac(b)
    tmp117(b)
    coil(b)
    receiver(b)
    can(b)
