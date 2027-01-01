"""Drawing kit for the IsoTherm sheets, on top of kicad-template-tools' Sheet.

Pins are looked up from the real symbols, so every wire starts at a pin and leaves it straight,
and power symbols always hang on a wire of their own (CONTRIBUTING.md of kicad-template-tools).
"""
import math
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

TT = Path(os.environ.get("KICAD_TEMPLATE_TOOLS", Path(__file__).resolve().parents[3] / "kicad-template-tools"))
sys.path[:0] = [str(TT / "common")]
from kicad_blocks import LEFT, Sheet, Text, library_pins, library_symbol  # noqa: E402
from kicad_blocks.parts import Part  # noqa: E402
from kicad_blocks.sexpr import Node  # noqa: E402
from kicad_blocks.sheet import RIGHT, value_only  # noqa: E402
from kicad_blocks.symbols import gigalib_symbol  # noqa: E402

KICAD = Path("/tmp/k10/usr/share/kicad/symbols")
HVTC = Path(__file__).resolve().parents[1] / "lib" / "IsoTherm.kicad_sym"
XH = "JST_XH_Upright:JST_XH_Upright_1x{:02d}_P2.50mm_SMD"
Pt = tuple[float, float]
PinInfo = tuple[float, float, float, float]       # x, y, outward dx, dy (sheet, y down)
BIG = 1.27      # 50 mil: IC designators and part numbers


def g(v: float) -> float:
    """Snap to the 1.27 mm grid."""
    return round(round(v / 1.27) * 1.27, 3)


def _placed(px: float, py: float, x: float, y: float, rot: int, mirror: bool) -> Pt:
    t = math.radians(rot)
    dx = px * math.cos(t) - py * math.sin(t)
    if mirror:
        dx = -dx
    return round(x + dx, 3), round(y - px * math.sin(t) - py * math.cos(t), 3)


def _unmangle(node: Any) -> Any:
    """library_symbol() reads KiCad 7/8 syntax; on KiCad 10 files it wraps (hide yes) as (yes (hide yes))."""
    if not isinstance(node, list):
        return node
    if len(node) == 2 and node[0] == "yes" and isinstance(node[1], list) and node[1][:1] == ["hide"]:
        return node[1]
    return [_unmangle(c) for c in node]


class Board:
    """A Sheet plus the pin positions of everything placed on it."""

    def __init__(self, sheet: Sheet, gnd: str = "GND") -> None:
        self.s, self.gnd_net = sheet, gnd
        self.pins: dict[str, dict[str, PinInfo]] = {}
        self.embedded: set[str] = set()
        self.flags = 0

    # -- symbols
    def _lib(self, lib_id: str) -> Node:
        lib, name = lib_id.split(":")
        path = HVTC if lib == "IsoTherm" else KICAD / f"{lib}.kicad_sym"
        node = _unmangle(library_symbol(path.read_text(encoding="utf-8"), lib_id))
        if lib_id not in self.embedded:
            self.embedded.add(lib_id)
            self.s.symbols.append(node)
        return node

    def _register(self, ref: str, node: Node, x: float, y: float, rot: int, mirror: bool, unit: int) -> list[str]:
        nums = []
        for p in library_pins(node):
            if p.unit not in (0, unit):
                continue
            px, py = _placed(p.x, p.y, x, y, rot, mirror)
            a = math.radians(p.angle + 180)
            ox, oy = _placed(math.cos(a), math.sin(a), 0, 0, rot, mirror)
            self.pins.setdefault(ref, {})[p.number] = (px, py, round(ox), round(oy))
            nums.append(p.number)
        return nums

    def ic(self, lib_id: str, ref: str, value: str, x: float, y: float, footprint: str, rot: int = 0,
           mirror: bool = False, unit: int = 1, texts: Mapping[str, Text] | None = None) -> None:
        """A symbol from KiCad's libraries or IsoTherm. Default texts: designator and part number above it."""
        node = self._lib(lib_id)
        nums = self._register(ref, node, x, y, rot, mirror, unit)
        top = min(p[1] for p in self.pins[ref].values()) if self.pins.get(ref) else y
        texts = texts or {"Reference": Text(x, top - 5.08, BIG), "Value": Text(x, top - 2.79, BIG)}
        self.s.symbol(lib_id, x, y, ref, nums, {"Value": value, "Footprint": footprint, "Datasheet": "",
                                                 "Description": ""}, texts, rot, unit, mirror)

    def part(self, p: Part, ref: str, x: float, y: float, rot: int, texts: Mapping[str, Text]) -> None:
        """A gigalib part (diode, TVS, oscillator...) with its fields."""
        self._register(ref, gigalib_symbol(p.symbol), x, y, rot, False, 1)
        self.s.part(p, ref, x, y, rot, texts, pins=list(self.pins[ref]))

    def cap(self, c: Part, ref: int, x: float, y: float, tight: bool = False) -> None:
        """Upright gigalib capacitor, pin 1 on top, centred on y."""
        self.s.cap(c, ref, x, y, tight)  # type: ignore[arg-type]
        self._register(f"C{ref}", gigalib_symbol(c.symbol), x, y, 270, False, 1)

    def cap_flat(self, c: Part, ref: int, x: float, y: float) -> None:
        """Lying gigalib capacitor, pin 1 on the right."""
        self.s.cap_flat(c, ref, x, y)  # type: ignore[arg-type]
        self._register(f"C{ref}", gigalib_symbol(c.symbol), x, y, 180, False, 1)

    def res(self, r: Part, ref: int, x: float, y: float, text_left: bool = False, rot: int = 270) -> None:
        """Upright gigalib resistor, pin 1 on top, centred on y. rot 0 for symbols drawn upright (VR37)."""
        self.s.part(value_only(r), f"R{ref}", x, y, rot, _rtexts(x, y, text_left))  # type: ignore[arg-type]
        self._register(f"R{ref}", gigalib_symbol(r.symbol), x, y, rot, False, 1)

    def res_flat(self, r: Part, ref: int, x: float, y: float, beside: bool = False) -> None:
        """Lying gigalib resistor, pin 1 on the right."""
        self.s.resistor_flat(r, ref, x, y, beside)  # type: ignore[arg-type]
        self._register(f"R{ref}", gigalib_symbol(r.symbol), x, y, 180, False, 1)

    # -- wiring
    def p(self, ref: str, num: str) -> Pt:
        x, y, _, _ = self.pins[ref][num]
        return x, y

    def out(self, ref: str, num: str, d: float = 2.54) -> Pt:
        """The point d mm out of a pin, along its direction."""
        x, y, ox, oy = self.pins[ref][num]
        return round(x + ox * d, 3), round(y + oy * d, 3)

    def wire(self, *pts: Pt) -> None:
        self.s.wire(*pts)

    def join(self, *pts: Pt) -> None:
        """Wire with a junction at every point but the ends."""
        self.s.wire(*pts)
        for q in pts[1:-1]:
            self.s.junction(*q)

    def to(self, ref: str, num: str, *pts: Pt, d: float = 2.54) -> None:
        """From a pin, straight out by d, then through pts."""
        self.wire(self.p(ref, num), self.out(ref, num, d), *pts)

    def rail(self, ref: str, num: str, net: str, d: float = 2.54) -> None:
        """A power or GND symbol on its own wire out of a pin. Sideways pins turn up (or down for GND)."""
        x, y, ox, oy = self.pins[ref][num]
        gnd = net.startswith("GND")
        end = self.out(ref, num, d)
        pts = [(x, y), end]
        if (gnd and oy != 1) or (not gnd and oy != -1):
            end = (end[0], round(end[1] + (2.54 if gnd else -2.54), 3))
            pts.append(end)
        self.wire(*pts)
        self.symbol_at(net, end)

    def symbol_at(self, net: str, at: Pt) -> None:
        """A power symbol at the end of a wire that is already drawn."""
        self.s.rail(net, *at)

    def ground_at(self, at: Pt, y: float) -> None:
        """Wire down from `at` to the GND line y, and a GND symbol there."""
        self.wire(at, (at[0], y))
        self.s.rail(self.gnd_net, at[0], y)

    def flag(self, at: Pt, net_y_from: Pt) -> None:
        """PWR_FLAG on its own wire, up from a point of a net that only passive pins drive."""
        self.wire(net_y_from, at)
        node = self._lib("power:PWR_FLAG")
        self.flags += 1
        ref = f"#FLG{self.s.path[-4:]}{self.flags}"
        self.s.symbol("power:PWR_FLAG", *at, ref, [p.number for p in library_pins(node)],
                      {"Value": "PWR_FLAG", "Footprint": "", "Datasheet": "", "Description": ""},
                      {"Value": Text(at[0], at[1] - 3.3, BIG)})

    def flag_rail(self, net: str, at: Pt) -> None:
        """A rail symbol and a PWR_FLAG on the two ends of a short horizontal wire, for a net that only
        passive pins (an inductor, a connector) drive."""
        self.symbol_at(net, at)
        self.flag((at[0] + 10.16, at[1]), at)

    def net(self, name: str, at: Pt, small: bool = True) -> None:
        """Name the wire passing through `at` (label text to the right, above the wire)."""
        self.s.label(name, *at, 0.635 if small else 1.27)

    def finish(self) -> None:
        """Split wires wherever another wire ends on them, and put a junction where three or more ends meet.
        KiCad only connects wires at their ends."""
        segs = []
        rest = []
        for item in self.s.items:
            if item[0] == "wire":
                segs.append(((float(item[1][1][1]), float(item[1][1][2])), (float(item[1][2][1]), float(item[1][2][2]))))
            elif item[0] != "junction":
                rest.append(item)
        ends = {p for seg in segs for p in seg}
        split = []
        for a, b in segs:
            inner = sorted((p for p in ends if p not in (a, b) and _on(p, a, b)),
                           key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1]))
            pts = [a, *inner, b]
            split += [(p, q) for p, q in zip(pts, pts[1:]) if p != q]
        unique = list(dict.fromkeys(tuple(sorted(sg)) for sg in split))
        self.s.items = rest
        count: dict[Pt, int] = {}
        for a, b in unique:
            self.s.wire(a, b)
            for p in (a, b):
                count[p] = count.get(p, 0) + 1
        for p, n in sorted(count.items()):
            if n >= 3:
                self.s.junction(*p)

    def nc(self, ref: str, *nums: str) -> None:
        for n in nums:
            self.s.no_connect(*self.p(ref, n))

    def note(self, text: str, at: Pt) -> None:
        self.s.note(text, *at)


def _rtexts(x: float, y: float, left: bool) -> dict[str, Text]:
    """Texts of an upright resistor, as Sheet.resistor places them."""
    if left:
        return {"Reference": Text(x - 1.27, y - 1.016, BIG, RIGHT), "Spec": Text(x - 1.524, y + 0.508, justify=RIGHT)}
    return {"Reference": Text(x + 2, y - 1.27, BIG, LEFT), "Spec": Text(x + 2, y + 1.27, justify=LEFT)}


def texts_right(x: float, y: float, lines: tuple[str, ...]) -> dict[str, Text]:
    """Designator in 50 mil and the other fields in 25 mil, left-justified, from (x, y) down."""
    out = {"Reference": Text(x, y, BIG, LEFT)}
    for i, key in enumerate(lines):
        out[key] = Text(x, y + 1.6 + 1.05 * i, justify=LEFT)
    return out


def _on(p: Pt, a: Pt, b: Pt) -> bool:
    """p lies on the straight segment a-b (horizontal or vertical)."""
    if a[0] == b[0] == p[0]:
        return min(a[1], b[1]) < p[1] < max(a[1], b[1])
    if a[1] == b[1] == p[1]:
        return min(a[0], b[0]) < p[0] < max(a[0], b[0])
    return False


def translate(node: Any, dx: float, dy: float) -> Any:
    """Move every position in an item by dx, dy."""
    if not isinstance(node, list):
        return node
    if node and node[0] in ("at", "xy") and len(node) >= 3:
        return [node[0], round(float(node[1]) + dx, 3), round(float(node[2]) + dy, 3), *node[3:]]
    return [translate(c, dx, dy) for c in node]
