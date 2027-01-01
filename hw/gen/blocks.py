"""Checked template blocks from kicad-template-tools, drawn and moved into place on a Board."""
import sys
from typing import Any

from kit import TT, Board, translate
from kicad_blocks import Block, Sheet

sys.path[:0] = [str(TT / "power" / "linear"), str(TT / "power" / "linear" / "LM3480"),
                str(TT / "power" / "linear" / "TLV1117"), str(TT / "clock"), str(TT / "clock" / "oscillator" / "CMOS")]
from cmos_gen import Clock  # noqa: E402
from lm3480_gen import Ldo as Lm3480  # noqa: E402
from tlv1117_gen import Ldo as Tlv1117  # noqa: E402


def _points(node: Any, out: list[tuple[float, float]]) -> None:
    if isinstance(node, list):
        if node and node[0] in ("xy",) or (node and node[0] == "at" and len(node) >= 3):
            out.append((float(node[1]), float(node[2])))
        for c in node:
            _points(c, out)


def _rename(node: Any, old: str, new: str) -> Any:
    """GND -> GND_HV in power symbols and their values."""
    if isinstance(node, list):
        return [_rename(c, old, new) for c in node]
    if node == f"a7_board:{old}":
        return type(node)(f"a7_board:{new}")
    if node == old:
        return type(node)(new)
    return node


def embed(b: Board, block: Block, x0: float, y0: float) -> dict[str, tuple[float, float]]:
    """Draw `block` with its top-left corner at (x0, y0). Returns where its local labels ended up."""
    tmp = Sheet(block.seed(b.s.project + b.s.path), b.s.project, b.s.path, b.s.pwr)
    block.draw(tmp)
    pts: list[tuple[float, float]] = []
    for item in tmp.items:
        if item[0] in ("wire", "symbol", "junction"):
            _points(item, pts)
    dx = round(round((x0 - min(p[0] for p in pts)) / 1.27) * 1.27, 3)
    dy = round(round((y0 - min(p[1] for p in pts)) / 1.27) * 1.27, 3)
    items = [translate(i, dx, dy) for i in tmp.items]
    if b.gnd_net != "GND":
        items = [_rename(i, "GND", b.gnd_net) for i in items]
        tmp.nets = {b.gnd_net if n == "GND" else n for n in tmp.nets}
    b.s.items += items
    b.s.parts |= tmp.parts
    b.s.nets |= tmp.nets
    ic = block.library_symbol()
    for sym in [*tmp.symbols, *([ic] if ic else [])]:
        if str(sym[1]) not in b.embedded:
            b.embedded.add(str(sym[1]))
            b.s.symbols.append(sym)
    b.s.pwr = tmp.pwr
    b.s.xs += [x + dx for x in tmp.xs]
    b.s.ys += [y + dy for y in tmp.ys]
    return {str(i[1]): (float(i[2][1]), float(i[2][2])) for i in items if i[0] == "label"}


__all__ = ["Clock", "Lm3480", "Tlv1117", "embed"]

sys.path[:0] = [str(TT / "power" / "switching"), str(TT / "power" / "switching" / "AP63356DV-7"),
                str(TT / "power" / "linear" / "TPS7A20")]
from ap63356_gen import Buck  # noqa: E402
from tps7a20_gen import Ldo as Tps7a20  # noqa: E402


def supply(side: str, ref: int) -> tuple[Block, Block]:
    """12 V (or the HV rectifier) -> AP63357 buck to 4 V -> TPS7A20 to 3.3 V."""
    hv = side == "HV"
    vin, tol, n = (12.0, 0.25, "_HV") if hv else (12.0, 0.1, "")
    buck = Buck(mpn="AP63357DV-7", vout=4.0, iout=0.1, vin=vin, vin_tol=tol, inductor="IHLP2525CZEK6R8M01",
                r_case="0603", vin_net="+VRAW_HV" if hv else "+12V", vout_net=f"+4V{n}",
                ref_u=ref, ref_l=ref, ref_c=ref, ref_r=ref)
    ldo = Tps7a20(vout=3.3, vin=4.0, vin_tol=0.03, iout=0.03 if hv else 0.07, r_case="0603",
                  vin_net=f"+4V{n}", vout_net=f"+3V3{n}", ref_u=ref + 1, ref_c=ref + 10)
    return buck, ldo


__all__ += ["Buck", "Tps7a20", "supply"]
