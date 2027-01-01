"""Rod transformer: two printed bobbins on a 20/16 mm acrylic tube, a ferrite rod potted in epoxy inside it,
coils 100 mm apart.

The rod is centred by two printed end plugs; the one at the top while pouring has a vent hole. The tube ends
sit in blind sockets in two rounded-A holders (holders.py).
Run `python3 transformer.py` to write the STEP files. Units: mm. Rod along X, PCB top at Z = 0.
"""
import cadquery as cq

from holders import AShape, axis_bore, body, check_and_export

A = AShape(apex_r=15.0, foot_y=19.0, thick=18.0)
COIL_GAP = 100.0          # between the inner bobbin flanges (the creepage path)
ROD_D, ROD_L = 10.0, 200.0           # Ferroxcube ROD10/200-4B1 (NiZn): 10 x 200 mm
TUBE_OD, TUBE_ID = 20.0, 16.0        # standard extruded acrylic tube
FIT = 0.3                 # diametral clearance on printed bores
SOCKET = 12.0             # tube depth inside each holder
PLUG_T, POCKET = 6.0, 2.0  # end plug thickness, depth of its rod pocket
VENT_D = 2.5               # vent/fill hole in one plug
END_GAP = 24.0            # outer bobbin flange to holder face: room for the 200 mm rod

WIND_L = 15.0             # winding width: 40 turns of 0.3 mm wire fit in one layer
CORE_T = 1.2              # bobbin wall under the winding
FLANGE_T, FLANGE_D = 1.5, 30.0
SLOT_W = 1.2              # lead-out slots for the wire
LEAD_Y = 6.0              # the two wire ends leave 12 mm apart
WIRE_D = 0.3              # enamelled wire, single layer
WIRE_PITCH = 0.34
TURNS = 40
PCB_T = 1.6

BOB_L = WIND_L + 2 * FLANGE_T
BORE = TUBE_OD + FIT
CORE_OD = BORE + 2 * CORE_T
FACE = COIL_GAP / 2 + BOB_L + END_GAP   # X of each holder's inner face
TUBE_HALF = FACE + SOCKET
assert abs(TUBE_HALF - (ROD_L / 2 + PLUG_T - POCKET)) < 0.01, "rod, plugs and tube lengths do not add up"


def rod() -> cq.Workplane:
    """The ferrite rod, centred."""
    return axis_bore(A, -ROD_L / 2, ROD_L / 2, ROD_D)


def tube() -> cq.Workplane:
    """The acrylic tube over the rod."""
    return axis_bore(A, -TUBE_HALF, TUBE_HALF, TUBE_OD).cut(axis_bore(A, -TUBE_HALF, TUBE_HALF, TUBE_ID))


def plug(vent: bool) -> cq.Workplane:
    """Printed end plug for the +X end: fills the tube bore, a pocket centres the rod end."""
    inner = TUBE_HALF - PLUG_T
    solid = axis_bore(A, inner, TUBE_HALF, TUBE_ID - 0.2).cut(axis_bore(A, inner, inner + POCKET, ROD_D + 0.3))
    if vent:        # off-centre, so epoxy can rise past the rod end
        hole = cq.Workplane("YZ", origin=(inner, 0, A.axis_z + (ROD_D + TUBE_ID) / 4)).circle(VENT_D / 2)
        solid = solid.cut(hole.extrude(PLUG_T))
    return solid


def potting() -> cq.Workplane:
    """The epoxy between rod and tube, plug to plug."""
    inner = TUBE_HALF - PLUG_T
    fill = axis_bore(A, -inner, inner, TUBE_ID).cut(axis_bore(A, -inner, inner, ROD_D))
    vent = cq.Workplane("YZ", origin=(inner, 0, A.axis_z + (ROD_D + TUBE_ID) / 4)).circle(VENT_D / 2).extrude(PLUG_T)
    return fill.union(vent)


def bobbin(x0: float) -> cq.Workplane:
    """Bobbin for the +X coil, inner flange at x0, with two lead-out slots at the bottom of the outer flange."""
    x1 = x0 + BOB_L
    solid = axis_bore(A, x0, x1, CORE_OD)
    solid = solid.union(axis_bore(A, x0, x0 + FLANGE_T, FLANGE_D)).union(axis_bore(A, x1 - FLANGE_T, x1, FLANGE_D))
    solid = solid.cut(axis_bore(A, x0, x1, BORE))
    for y in (-LEAD_Y, LEAD_Y):
        slot = cq.Workplane("XY").box(FLANGE_T + 0.2, SLOT_W, FLANGE_D / 2 - CORE_OD / 2 + 1.0,
                                      centered=(False, True, False))
        solid = solid.cut(slot.translate((x1 - FLANGE_T - 0.1, y, A.axis_z - FLANGE_D / 2 - 0.5)))
    return solid


def _segment(p: tuple[float, float, float], q: tuple[float, float, float]) -> cq.Solid:
    """A straight piece of wire from p to q, rounded at both ends."""
    v = cq.Vector(*q) - cq.Vector(*p)
    rod_ = cq.Solid.makeCylinder(WIRE_D / 2, v.Length, cq.Vector(*p), v)
    return rod_.fuse(cq.Solid.makeSphere(WIRE_D / 2, cq.Vector(*q), angleDegrees1=-90, angleDegrees2=90))


def wire_route(x0: float) -> list[tuple[float, float, float]]:
    """Lead-out pad positions (model X, Y) of the +X coil: start lead first, then finish lead."""
    x_slot = x0 + BOB_L - FLANGE_T / 2
    return [(x_slot, LEAD_Y, 0.0), (x_slot, -LEAD_Y, 0.0)]


def winding(x0: float) -> cq.Workplane:
    """TURNS of wire in one layer, start and finish led out through the flange slots into the PCB."""
    r = CORE_OD / 2 + WIRE_D / 2 + 0.03
    x_in = x0 + FLANGE_T + WIRE_D / 2 + 0.05
    length = TURNS * WIRE_PITCH
    helix = cq.Wire.makeHelix(WIRE_PITCH, length, r, center=cq.Vector(0, 0, 0), dir=cq.Vector(0, 0, 1))
    profile = cq.Wire.makeCircle(WIRE_D / 2, cq.Vector(r, 0, 0), cq.Vector(0, 1, 0))
    coil = cq.Solid.sweep(profile, [], helix, isFrenet=True)
    # helix runs along local Z from the start point (r, 0, 0): lay it along X with the start at the bottom
    coil = coil.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)
    coil = coil.translate(cq.Vector(x_in, 0, A.axis_z))
    z_wind = A.axis_z - r
    x_out = x_in + length
    (xs, ys, _), (_, yf, _) = wire_route(x0)
    z_over = z_wind - WIRE_D - 0.1   # start lead runs back over the winding
    start = [(x_in, 0, z_wind), (x_in, 0, z_over), (x_out, ys, z_over), (xs, ys, z_over), (xs, ys, -PCB_T - 1.5)]
    finish = [(x_out, 0, z_wind), (x_out, yf, z_wind - 0.05), (xs, yf, z_wind - 0.05), (xs, yf, -PCB_T - 1.5)]
    pieces = [coil] + [_segment(p, q) for path in (start, finish) for p, q in zip(path, path[1:])]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(pieces))


def holder() -> cq.Workplane:
    """Holder for the +X end: blind socket for the tube; the rod is trapped inside the tube."""
    return body(A, FACE).cut(axis_bore(A, FACE, FACE + SOCKET, TUBE_OD + FIT))


def build() -> dict[str, cq.Workplane]:
    """All parts in place."""
    x0 = COIL_GAP / 2
    return {"holder_primary": holder().mirror("YZ"), "holder_secondary": holder(),
            "bobbin_primary": bobbin(x0).mirror("YZ"), "bobbin_secondary": bobbin(x0),
            "winding_primary": winding(x0).mirror("YZ"), "winding_secondary": winding(x0),
            "tube": tube(), "ferrite_rod": rod(), "end_plug_vent": plug(True),
            "end_plug": plug(False).mirror("YZ"), "potting_epoxy": potting()}


COLORS = {"holder_primary": (0.92, 0.9, 0.84), "holder_secondary": (0.92, 0.9, 0.84),
          "bobbin_primary": (0.95, 0.55, 0.15), "bobbin_secondary": (0.95, 0.55, 0.15),
          "winding_primary": (0.78, 0.45, 0.2), "winding_secondary": (0.78, 0.45, 0.2),
          "tube": (0.65, 0.85, 0.95), "ferrite_rod": (0.3, 0.3, 0.32),
          "end_plug_vent": (0.95, 0.55, 0.15), "end_plug": (0.95, 0.55, 0.15), "potting_epoxy": (0.85, 0.8, 0.55)}

if __name__ == "__main__":
    print(f"tube {2 * TUBE_HALF:.0f} mm, rod {ROD_L:.0f} mm, rod end play {(2 * TUBE_HALF - ROD_L) / 2:.1f} mm a side")
    check_and_export(build(), COLORS, ["holder_primary", "holder_secondary", "bobbin_primary",
                                          "end_plug_vent", "end_plug"], "rod_transformer")
