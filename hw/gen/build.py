"""Write the IsoTherm project: root sheet plus the child sheets, each drawn on a Board."""
import json
import sys
import uuid
from collections.abc import Callable
from pathlib import Path

from kit import Board, translate
from kicad_blocks import Sheet
from kicad_blocks.sexpr import Q, dump

import hv
import lv_io
import lv_mcu

OUT = Path(__file__).resolve().parents[1]     # hw/, the KiCad project folder
PROJECT = "IsoTherm"
SHEETS: list[tuple[str, str, str, Callable[[Board], None], float]] = [
    ("HV side", "hv", "GND_HV", hv.build, 5.08),
    ("LV MCU and power", "lv_mcu", "GND", lv_mcu.build, 5.08),
    ("LV I/O", "lv_io", "GND", lv_io.build, 0.0),
]


def uid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"IsoTherm/{name}"))


def child(name: str, fname: str, gnd: str, draw: Callable[[Board], None], down: float, root: str) -> None:
    sid = uid(fname)
    sheet = Sheet(f"IsoTherm/{fname}", PROJECT, f"/{root}/{sid}", 1)
    board = Board(sheet, gnd)
    draw(board)
    sheet.items = [translate(i, 0, down) for i in sheet.items]       # clear of the frame
    board.finish()
    text = dump(["kicad_sch", ["version", "20251028"], ["generator", Q("IsoTherm_gen")], ["generator_version", Q("1.0")],
                 ["uuid", Q(uid(fname + "/file"))], ["paper", Q("A4")],
                 ["title_block", ["title", Q(name)]], *sheet.body(None), ["embedded_fonts", "no"]])
    (OUT / f"{fname}.kicad_sch").write_text(text + "\n", encoding="utf-8")


def main() -> None:
    root = uid("root")
    boxes = []
    for i, (name, fname, gnd, draw, down) in enumerate(SHEETS):
        child(name, fname, gnd, draw, down, root)
        x = 30 + i * 60
        boxes.append(["sheet", ["at", x, 40], ["size", 45, 25], ["stroke", ["width", 0.15], ["type", "solid"]],
                      ["fill", ["color", 0, 0, 0, 0]], ["uuid", Q(uid(fname))],
                      ["property", Q("Sheetname"), Q(name), ["at", x, 39, 0], ["effects", ["justify", "left", "bottom"]]],
                      ["property", Q("Sheetfile"), Q(f"{fname}.kicad_sch"), ["at", x, 66, 0],
                       ["effects", ["justify", "left", "top"]]],
                      ["instances", ["project", Q(PROJECT), ["path", Q(f"/{root}"), ["page", Q(str(i + 2))]]]]])
    (OUT / f"{PROJECT}.kicad_sch").write_text(dump(
        ["kicad_sch", ["version", "20251028"], ["generator", Q("IsoTherm_gen")], ["generator_version", Q("1.0")],
         ["uuid", Q(root)], ["paper", Q("A4")], ["title_block", ["title", Q("IsoTherm")]],
         ["lib_symbols"], *boxes, ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]],
         ["embedded_fonts", "no"]]) + "\n", encoding="utf-8")
    (OUT / f"{PROJECT}.kicad_pro").write_text(json.dumps({"meta": {"filename": f"{PROJECT}.kicad_pro", "version": 3}}))
    print("wrote", [f.name for f in sorted(OUT.glob("*.kicad_*"))], file=sys.stderr)


if __name__ == "__main__":
    main()
