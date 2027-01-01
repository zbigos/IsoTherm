"""What both STM32F103CBs need around them: supplies, BOOT0 and NRST."""
from kit import Board
from kicad_blocks import cap, resistor

TOP = ("1", "24", "36", "48", "9")          # VBAT, VDD x3, VDDA: the pins along the top
CAPS = ("GRM188R72A104KA35D", "GRM188R72A104KA35D", "GRM188R72A104KA35D", "GRM188R61C475KE11D")


def supplies(b: Board, u: str, rail: str, join: float, cap_xs: tuple[float, ...], gnd_y: float, first: int) -> None:
    """Top supply pins up to one wire at `join`, the capacitors to the left of them on it, one rail symbol
    at its left end. VSS and VSSA meet below the MCU at one GND symbol. Capacitors are numbered from `first`."""
    xs = sorted(b.p(u, n)[0] for n in TOP)
    b.wire((xs[-1], join), (cap_xs[0] - 5.08, join))
    for n in TOP:
        b.wire(b.p(u, n), (b.p(u, n)[0], join))
    for i, (x, mpn) in enumerate(zip(cap_xs, CAPS)):
        ref = first + i
        b.cap(cap(mpn), ref, x, join + 5.08)
        b.wire((x, join), b.p(f"C{ref}", "1"))
        b.ground_at(b.p(f"C{ref}", "2"), gnd_y)
    left = cap_xs[0] - 5.08
    b.wire((left, join), (left, join - 2.54))
    b.symbol_at(rail, (left, join - 2.54))
    vss, vssa = b.p(u, "23"), b.p(u, "8")
    low = vss[1] + 2.54
    b.wire(vss, (vss[0], low), (vssa[0], low), vssa)
    mid = round((vss[0] + vssa[0]) / 2 / 1.27) * 1.27
    b.wire((mid, low), (mid, low + 2.54))
    b.symbol_at(b.gnd_net, (mid, low + 2.54))


def boot_reset(b: Board, u: str, r_ref: int, c_ref: int, gnd: str, text_left: bool | None = None) -> None:
    """BOOT0 to GND through 10k, 100 nF on NRST. Both on the side the pins face, standing down to GND."""
    for pin, place in (("44", "r"), ("7", "c")):
        x, y, ox, _ = b.pins[u][pin]
        px = round(x + ox * (7.62 if place == "r" else 22.86), 3)
        if place == "r":
            b.res(resistor("10k", "0603"), r_ref, px, y + 5.08, text_left=ox > 0 if text_left is None else text_left)
            b.wire((x, y), (px, y), b.p(f"R{r_ref}", "1"))
            b.ground_at(b.p(f"R{r_ref}", "2"), y + 12.7)
            b.net(f"{u}_BOOT0", (min(x, px) + 0.64, y))
        else:
            b.cap(cap("GRM188R72A104KA35D"), c_ref, px, y + 5.08)
            b.wire((x, y), (px, y), b.p(f"C{c_ref}", "1"))
            b.ground_at(b.p(f"C{c_ref}", "2"), y + 12.7)
            b.net(f"{u}_NRST", (min(x, px) + 3.81, y))
