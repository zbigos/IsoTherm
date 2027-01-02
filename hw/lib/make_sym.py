"""Write IsoTherm.kicad_sym: the optical link and rod transformer as two-unit symbols, and the type K socket.

Units sit on different sheets (HV and LV side) but share one footprint. The bodies are copied from
KiCad's own LED, Q_Photo_NPN and L_Ferrite symbols, so they look like the rest of the library.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stock import dump, load   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
Tree = list


def renumber(node: Tree, numbers: dict[str, str], names: dict[str, str]) -> Tree:
    """Copy of a stock sub-symbol with pin numbers (and optionally names) changed."""
    out: Tree = []
    for c in node:
        if isinstance(c, list) and c[0] == "pin":
            c = [x if not (isinstance(x, list) and x[0] in ("number", "name")) else
                 [x[0], f'"{(numbers if x[0] == "number" else names).get(x[1].strip(chr(34)), x[1].strip(chr(34)))}"',
                  *x[2:]] for x in c]
        elif isinstance(c, list):
            c = renumber(c, numbers, names)
        out.append(c)
    return out


def _pull_in(node: Tree) -> Tree:
    """Move a polyline that reaches past x = -3.3 (the LED's emission arrows) inside the pins' span."""
    pts = [c for c in node if isinstance(c, list) and c[0] == "pts"]
    xs = [float(p[1]) for p in pts[0][1:]] if pts else []
    if node[0] != "polyline" or not xs or min(xs) > -3.3:
        return node
    moved = ["pts", *(["xy", f"{float(p[1]) + 1.27:g}", f"{float(p[2]) - 0.762:g}"] for p in pts[0][1:])]
    return [c if c is not pts[0] else moved for c in node]


def unit(name: str, n: int, stock: str, numbers: dict[str, str], names: dict[str, str] | None = None) -> Tree:
    """Merge a stock symbol's drawing and pins into unit n of `name`."""
    lib, sym = stock.split(":")
    body = [c for c in load(lib, sym) if isinstance(c, list) and c[0] == "symbol"]
    items = [_pull_in(x) if isinstance(x, list) else x for b in body for x in b[2:]]
    return ["symbol", f'"{name}_{n}_1"', *renumber(items, numbers, names or {})]


def prop(key: str, val: str, at: tuple[float, float], hide: bool = False, left: bool = False) -> str:
    """Symbol field."""
    return (f'(property "{key}" "{val}" (at {at[0]} {at[1]} 0) (effects (font (size 1.27 1.27)) '
            f'{"(justify left)" if left else ""} {"(hide yes)" if hide else ""}))')


def symbol(name: str, ref: str, value: str, fp: str, descr: str, units: list[Tree], ref_at: tuple[float, float],
           extra: str = "", pin_names: str = "(pin_names (offset 0.254) (hide yes))") -> str:
    """Whole symbol text."""
    return (f'(symbol "{name}" {pin_names} (pin_numbers (hide yes)) (exclude_from_sim no) (in_bom yes) '
            f'(on_board yes) {prop("Reference", ref, ref_at, left=True)} '
            f'{prop("Value", value, (ref_at[0], ref_at[1] - 2.54), left=True)} '
            f'{prop("Footprint", "IsoTherm:" + fp, (0, 0), True)} {prop("Datasheet", "", (0, 0), True)} '
            f'{prop("Description", descr, (0, 0), True)} {extra} {" ".join(dump(x) for x in units)})')


def typek() -> str:
    """Two-pin socket, pin 1 K+ and pin 2 K-, pins at the same places as Conn_01x02."""
    g = ('(symbol "TypeK_Socket_0_1" (rectangle (start -2.54 1.27) (end 2.54 -3.81) (stroke (width 0.254) '
         '(type default)) (fill (type background))))')
    pins = " ".join(
        f'(pin passive line (at -5.08 {y} 0) (length 2.54) (name "{n}" (effects (font (size 1.27 1.27)))) '
        f'(number "{num}" (effects (font (size 1.27 1.27)))))'
        for num, n, y in (("1", "K+", 0), ("2", "K-", -2.54)))
    return (f'(symbol "TypeK_Socket" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) '
            f'{prop("Reference", "J", (0, 3.048))} {prop("Value", "TypeK_Socket", (0, -6.096))} '
            f'{prop("Footprint", "IsoTherm:TypeK_Miniature_Socket_PCB", (0, 0), True)} {prop("Datasheet", "", (0, 0), True)} '
            f'{prop("Description", "Miniature type K thermocouple socket, thermocouple-alloy contacts", (0, 0), True)} '
            f'{g} (symbol "TypeK_Socket_1_1" {pins}))')


def ucc27201a() -> str:
    """TI UCC27201A half-bridge gate driver, SOIC-8 (D): supply and inputs left; HO on top, then HB and HS 5.08 apart so the bootstrap capacitor spans them, then LO."""
    left = (("1", "VDD", "power_in", 5.08), ("5", "HI", "input", 0), ("6", "LI", "input", -2.54), ("7", "VSS", "power_in", -7.62))
    right = (("3", "HO", "output", 5.08), ("2", "HB", "passive", 2.54), ("4", "HS", "passive", -2.54), ("8", "LO", "output", -7.62))
    pins = " ".join(
        f'(pin {kind} line (at {x} {y} {ang}) (length 2.54) (name "{n}" (effects (font (size 1.27 1.27)))) '
        f'(number "{num}" (effects (font (size 1.27 1.27)))))'
        for side, x, ang in ((left, -10.16, 0), (right, 10.16, 180)) for num, n, kind, y in side)
    g = ('(symbol "UCC27201A_0_1" (rectangle (start -7.62 7.62) (end 7.62 -10.16) (stroke (width 0.254) '
         '(type default)) (fill (type background))))')
    return (f'(symbol "UCC27201A" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) '
            f'{prop("Reference", "U", (-7.62, 11.43), left=True)} {prop("Value", "UCC27201ADR", (-7.62, 8.89), left=True)} '
            f'{prop("Footprint", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", (0, 0), True)} '
            f'{prop("Datasheet", "https://www.ti.com/lit/gpn/ucc27201a", (0, 0), True)} '
            f'{prop("Description", "120 V 3 A half-bridge gate driver, 5 V UVLO, input interlock, bootstrap diode, SOIC-8", (0, 0), True)} '
            f'{prop("Manufacturer", "Texas Instruments", (0, 0), True)} {prop("MPN", "UCC27201ADR", (0, 0), True)} '
            f'{g} (symbol "UCC27201A_1_1" {pins}))')


def main() -> None:
    """Write the library."""
    opto = symbol("OptoLink", "U", "OptoLink_TSAL6200_BPW85C", "OptoLink_TSAL6200_BPW85C_100mm",
                  "IR LED (unit A, HV side) and phototransistor (unit B, LV side) 100 mm apart in a tube",
                  [unit("OptoLink", 1, "Device:LED", {"1": "2", "2": "1"}),
                   unit("OptoLink", 2, "Device:Q_Photo_NPN", {"1": "3", "2": "4"})], (5.08, 1.27))
    rod = symbol("RodTransformer", "T", "RodTransformer_100mm", "RodTransformer_100mm",
                 "Ferrite rod transformer: primary (unit A, LV side) and secondary (unit B, HV side) 100 mm apart",
                 [unit("RodTransformer", 1, "Device:L_Ferrite", {}),
                  unit("RodTransformer", 2, "Device:L_Ferrite", {"1": "3", "2": "4"})], (3.81, 1.27))
    with open(os.path.join(HERE, "IsoTherm.kicad_sym"), "w") as fh:
        fh.write(f'(kicad_symbol_lib (version 20241209) (generator "IsoTherm_make_sym") {opto} {rod} {typek()} {ucc27201a()})')


if __name__ == "__main__":
    main()
