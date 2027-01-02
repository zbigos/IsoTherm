"""Optical link: TSAL6200 LED and BPW85C phototransistor facing each other through an acrylic tube.

Each end sits in a rounded-A holder (holders.py) fixed to the PCB with two M3 heat-set inserts.
Run `python3 optical_link.py` to write the STEP files. Units: mm. Tube along X, PCB top at Z = 0.
"""
import cadquery as cq

from holders import AShape, axis_bore, body, check_and_export

A = AShape(axis_z=24.0)   # lower than the transformer's 30 mm so the leads reach the board (see check_leads)
EXPOSED = 184.0           # bare tube between the holders: tube 208 mm, the same as the transformer
SOCKET = 12.0             # tube depth inside each holder
TUBE_OD, TUBE_ID = 10.0, 8.0
FIT = 0.3                 # diametral clearance on printed bores

# (body diameter, flange diameter, tip to top of flange, flange thickness, lead pitch), from the package drawings:
# TSAL6200 (Vishay 81010, drawing 6.544-5259.06-4): body 5, flange 5.8, 7.7 to the flange, 8.7 to the seating plane.
# BPW85C (Vishay 81531, drawing 6.544-5054.01-4): body 3, flange 3.2, 3.4 to the flange, 4.4 to the seating plane.
LED = (5.0, 5.8, 7.7, 1.0, 2.54)
SENSOR = (3.0, 3.2, 3.4, 1.0, 2.54)
# Shortest lead of each, datasheet length to the seating plane: TSAL6200 cathode 34.3 - 1 = 33.3, BPW85C collector
# 34.4 - 1.5 = 32.9. Anode is the TSAL6200's long lead (flat on the cathode side); collector is the BPW85C's short one.
SHORT_LEAD = {"TSAL6200": 33.3, "BPW85C": 32.9}
PCB_T, LEAD_OUT = 1.6, 1.0   # board thickness, lead left below it for the solder joint
SPREAD = 5.08             # lead spacing at the board: the leads splay out from 2.54 mm after leaving the holder
FACE = EXPOSED / 2        # X of each holder's inner face


def holder(part: tuple[float, ...]) -> cq.Workplane:
    """Holder for the +X end; the part goes in from the back."""
    body_d, flange_d, length, flange_t, _ = part
    tube_end = FACE + SOCKET
    seat, tip = seats(part)
    solid = body(A, FACE)
    solid = solid.cut(axis_bore(A, FACE, tube_end, TUBE_OD + FIT))
    solid = solid.cut(axis_bore(A, tube_end, tip, TUBE_ID))       # open light path up to the part's tip
    solid = solid.cut(axis_bore(A, tip, seat, body_d + 0.15))
    return solid.cut(axis_bore(A, seat, FACE + A.thick, flange_d + 0.3))


def seats(part: tuple[float, ...]) -> tuple[float, float]:
    """(flange top, tip) X of a part whose flange sits flush with the holder's back face."""
    _, _, length, flange_t, _ = part
    seat = FACE + A.thick - flange_t
    return seat, seat - length


def check_leads() -> None:
    """Each part's shortest lead must reach through the board: out of the holder, over to the pad, down."""
    pad_x = FACE + A.thick + 3.0
    for name, part in (("TSAL6200", LED), ("BPW85C", SENSOR)):
        seat, tip = seats(part)
        assert tip >= FACE + SOCKET, f"{name} tip inside the tube"
        need = (pad_x - seat - part[3]) + A.axis_z + PCB_T + LEAD_OUT
        assert need <= SHORT_LEAD[name] - 1.0, f"{name}: leads need {need:.1f} mm, shortest is {SHORT_LEAD[name]}"
        print(f"{name}: needs {need:.1f} mm of lead, shortest is {SHORT_LEAD[name]} mm")


def tube() -> cq.Workplane:
    """The acrylic tube."""
    half = FACE + SOCKET
    return axis_bore(A, -half, half, TUBE_OD).cut(axis_bore(A, -half, half, TUBE_ID))


def component(part: tuple[float, ...]) -> cq.Workplane:
    """THT part on the +X end, lens to the tube: domed body, flange, leads bent down into the PCB."""
    body_d, flange_d, length, flange_t, pitch = part
    seat, tip = seats(part)
    r = body_d / 2
    dome = cq.Workplane("XY").add(cq.Solid.makeSphere(
        r, cq.Vector(tip + r, 0, A.axis_z), dir=cq.Vector(-1, 0, 0),
        angleDegrees1=0, angleDegrees2=90, angleDegrees3=360))
    solid = axis_bore(A, tip + r, seat, body_d).union(dome).union(axis_bore(A, seat, seat + flange_t, flange_d))
    out = FACE + A.thick + 3.0
    for s in (-1, 1):
        run = cq.Workplane("XY").box(out + 0.25 - seat - flange_t, 0.5, 0.5, centered=(False, True, True))
        splay = cq.Workplane("XY").box(0.5, (SPREAD - pitch) / 2 + 0.5, 0.5, centered=(True, False, True))
        drop = cq.Workplane("XY").box(0.5, 0.5, A.axis_z + 3.0, centered=(True, True, False))
        solid = solid.union(run.translate((seat + flange_t, s * pitch / 2, A.axis_z)))
        splay = splay.translate((out, pitch / 2 - 0.25, A.axis_z)) if s > 0 else splay.mirror("XZ").translate(
            (out, -pitch / 2 + 0.25, A.axis_z))
        solid = solid.union(splay)
        solid = solid.union(drop.translate((out, s * SPREAD / 2, -3.0)))
    return solid


def build() -> dict[str, cq.Workplane]:
    """All parts in place."""
    return {"led_holder": holder(LED).mirror("YZ"), "sensor_holder": holder(SENSOR), "tube": tube(),
            "led_TSAL6200": component(LED).mirror("YZ"), "phototransistor_BPW85C": component(SENSOR)}


COLORS = {"led_holder": (0.92, 0.9, 0.84), "sensor_holder": (0.92, 0.9, 0.84), "tube": (0.65, 0.85, 0.95),
          "led_TSAL6200": (0.35, 0.35, 0.75), "phototransistor_BPW85C": (0.15, 0.15, 0.15)}

if __name__ == "__main__":
    check_leads()
    check_and_export(build(), COLORS, ["led_holder", "sensor_holder"], "optical_link")
