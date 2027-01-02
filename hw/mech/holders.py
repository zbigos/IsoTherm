"""Rounded-A holder shared by the optical link and the rod transformer.

The A stands on the PCB (Z = 0) with its axis along X. Each holder is built for the +X end,
inner face at x0, and mirrored for the other end. Two M3 heat-set inserts go into its feet.
"""
from dataclasses import dataclass

import cadquery as cq
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union


@dataclass(frozen=True)
class AShape:
    """Size of a rounded-A holder, in mm."""

    axis_z: float = 30.0      # axis height above the PCB
    apex_r: float = 9.5       # outer radius of the rounded top
    foot_y: float = 15.0      # insert spacing is 2 x foot_y
    foot_w: float = 10.0
    foot_h: float = 6.0
    bar_z: float = 10.0       # underside of the crossbar
    bar_h: float = 4.5
    round_r: float = 1.5      # outside corner radius
    thick: float = 24.0       # along X
    skin: float = 1.0         # back face left solid, no counter or arch
    insert_d: float = 4.0     # ruthex M3 x 5.7 (OD 4.6): 4.0 mm hole, at least 6.7 deep (L + 1), 1.6 mm wall
    insert_depth: float = 6.7


def profile(a: AShape, filled: bool = False) -> Polygon:
    """Outline of the A in the YZ plane: hull of top and feet, minus arch and counter unless filled."""
    apex = Point(0, a.axis_z).buffer(a.apex_r)
    feet = [Polygon([(s * a.foot_y - a.foot_w / 2, 0), (s * a.foot_y + a.foot_w / 2, 0),
                     (s * a.foot_y + a.foot_w / 2, a.foot_h), (s * a.foot_y - a.foot_w / 2, a.foot_h)])
            for s in (-1, 1)]
    shape = unary_union([apex, *feet]).convex_hull
    if not filled:
        inner = a.foot_y - a.foot_w / 2
        arch = Polygon([(-inner, -1), (inner, -1), (inner - 2.5, a.bar_z), (2.5 - inner, a.bar_z)])
        top = a.bar_z + a.bar_h
        counter = Polygon([(-6.5, top), (6.5, top), (0, a.axis_z - a.apex_r + 1.5)])
        shape = shape.difference(arch).difference(counter)
    shape = shape.buffer(1.5).buffer(-1.5).buffer(-a.round_r).buffer(a.round_r)  # fillet in, round out
    flat = Polygon([(-80, 0), (80, 0), (80, 100), (-80, 100)])  # keep the base flat on the PCB
    return shape.intersection(flat).simplify(0.02)


def _extrude(poly: Polygon, x0: float, length: float) -> cq.Workplane:
    """Extrude a shapely polygon (with holes) along +X from x0."""
    solid = cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(list(poly.exterior.coords)[:-1]).close().extrude(length)
    for ring in poly.interiors:
        hole = cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(list(ring.coords)[:-1]).close().extrude(length)
        solid = solid.cut(hole)
    return solid


def axis_bore(a: AShape, x0: float, x1: float, dia: float) -> cq.Workplane:
    """Cylinder on the holder axis from x0 to x1."""
    return cq.Workplane("YZ", origin=(x0, 0, a.axis_z)).circle(dia / 2).extrude(x1 - x0)


def body(a: AShape, x0: float) -> cq.Workplane:
    """Holder blank for the +X end: open A, solid last `skin` mm, inserts in the feet."""
    back = x0 + a.thick - a.skin
    solid = _extrude(profile(a), x0, a.thick - a.skin).union(_extrude(profile(a, True), back, a.skin))
    inserts = (cq.Workplane("XY").pushPoints([(x0 + a.thick / 2, a.foot_y), (x0 + a.thick / 2, -a.foot_y)])
               .circle(a.insert_d / 2).extrude(a.insert_depth))
    return solid.cut(inserts)


def check_and_export(parts: dict[str, cq.Workplane], colors: dict[str, tuple[float, float, float]],
                     printed: list[str], assembly: str) -> None:
    """Report overlaps, export printed parts one by one and everything as an assembly."""
    names = list(parts)
    for i, n1 in enumerate(names):
        for n2 in names[i + 1:]:
            clash = parts[n1].intersect(parts[n2]).val()
            vol = clash.Volume() if clash and not clash.isNull() else 0.0
            if vol > 1e-3:
                print(f"OVERLAP {n1} / {n2}: {vol:.3f} mm3")
    for name in printed:
        solid = parts[name].val()
        bb = solid.BoundingBox()
        print(f"{name}: valid {solid.isValid()}, {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, "
              f"{solid.Volume() / 1000:.1f} cm3")
        cq.exporters.export(parts[name], f"{name}.step")
    asm = cq.Assembly(name=assembly)
    for name, obj in parts.items():
        asm.add(obj, name=name, color=cq.Color(*colors[name]))
    asm.export(f"{assembly}_assembly.step")
