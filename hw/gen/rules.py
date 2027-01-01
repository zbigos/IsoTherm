"""The drawing rules of kicad-template-tools' tests/test_drawing.py, run on schematic files, plus the ERC result."""
import collections
import json
import math
import os
import sys
from typing import Any

import kit  # noqa: F401  (puts kicad_blocks on the path)
from kicad_blocks.sexpr import parse
from kicad_blocks.symbols import library_pins

sys.path.insert(0, str(kit.TT / "tests"))
from helpers import placed  # noqa: E402


def point(at: Any) -> tuple[float, float]:
    return round(float(at[1]), 3), round(float(at[2]), 3)


def check(path: str) -> list[str]:
    """Problems found in one sheet."""
    items: Any = parse(open(path, encoding="utf-8").read())
    if items and items[0] == "kicad_sch":
        items = items[1:]
    libs = next((i for i in items if i[0] == "lib_symbols"), ["lib_symbols"])[1:]
    library = {str(s[1]): library_pins(s) for s in libs}
    wires = [[point(p) for p in i[1][1:]] for i in items if i[0] == "wire"]
    ends = [p for w in wires for p in w]
    junctions = {point(i[1]) for i in items if i[0] == "junction"}
    out = []
    for item in (i for i in items if i[0] == "symbol"):
        lib = str(item[1][1])
        at = point(item[2])
        ref = next(str(c[2]) for c in item if c[0] == "property" and str(c[1]) == "Reference")
        if lib.startswith(("a7_board:", "power:")):
            if ends.count(at) != 1 or at in junctions:
                out.append(f"power symbol {lib} at {at} is not alone on a wire end")
            continue
        unit = next(int(c[1]) for c in item if c[0] == "unit")
        turn = math.radians(float(item[2][3]))
        for pin in library[lib]:
            if pin.unit not in (0, unit):
                continue
            end = placed(item, pin.x, pin.y)
            if any(sorted(w)[0] < end < sorted(w)[1] and (w[0][0] == end[0] == w[1][0] or w[0][1] == end[1] == w[1][1])
                   for w in wires):
                out.append(f"{ref} pin {pin.number} touches a passing wire")
            o = math.radians(pin.angle) + turn + math.pi
            if any(c[0] == "mirror" for c in item):
                o = math.pi - o
            others = [b if a == end else a for a, b in wires if end in (a, b)]
            ahead = [q for q in others if (q[0] - end[0]) * math.cos(o) - (q[1] - end[1]) * math.sin(o) > 1.2]
            if others and not ahead:
                out.append(f"{ref} pin {pin.number}: wire does not leave straight")
    return out


def erc() -> None:
    data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "erc.json")))
    count: collections.Counter[str] = collections.Counter()
    for s in data["sheets"]:
        for v in s["violations"]:
            count[v["type"]] += 1
            if v["type"] not in ("lib_symbol_issues", "footprint_link_issues", "lib_symbol_mismatch"):
                print("  ERC", s["path"], v["type"], v["description"], [i["description"] for i in v["items"]][:3])
    print("ERC:", dict(count))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        problems = check(f)
        print(f"== rules {f.split('/')[-1]}: {len(problems)}")
        for p in problems:
            print("  ", p)
    erc()
