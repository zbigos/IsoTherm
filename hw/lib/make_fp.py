"""Write the IsoTherm.pretty footprints from the CadQuery model parameters, so pads match the models.

Footprint Y points down, model Y up: a model point (x, y) is footprint (x, -y).
"""
import os
import shutil
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mech"))
import optical_link as ol   # noqa: E402
import transformer as tr    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PRETTY = os.path.join(HERE, "IsoTherm.pretty")
MODELS = os.path.join(HERE, "3d")
MECH = os.path.join(HERE, "..", "mech")
Pt = tuple[float, float]


def u() -> str:
    """Fresh uuid."""
    return f'(uuid "{uuid.uuid4()}")'


class Fp:
    """One footprint being written."""

    def __init__(self, name: str, descr: str, model: str, offset: tuple[float, float, float] = (0, 0, 0),
                 rotate: tuple[float, float, float] = (0, 0, 0), vendor: bool = False) -> None:
        self.name, self.descr, self.model = name, descr, model
        self.offset, self.rotate, self.vendor = offset, rotate, vendor
        self.items: list[str] = []

    def line(self, a: Pt, b: Pt, layer: str, w: float = 0.12) -> None:
        """Straight line."""
        self.items.append(f'(fp_line (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) '
                          f'(stroke (width {w}) (type solid)) (layer "{layer}") {u()})')

    def rect(self, a: Pt, b: Pt, layer: str, w: float = 0.12) -> None:
        """Rectangle outline."""
        self.items.append(f'(fp_rect (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) '
                          f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}") {u()})')

    def circle(self, c: Pt, r: float, layer: str, w: float = 0.12, fill: bool = False) -> None:
        """Circle."""
        self.items.append(f'(fp_circle (center {c[0]:.3f} {c[1]:.3f}) (end {c[0] + r:.3f} {c[1]:.3f}) '
                          f'(stroke (width {w}) (type solid)) (fill {"yes" if fill else "no"}) (layer "{layer}") {u()})')

    def pad(self, num: str, at: Pt, drill: float, size: float = 1.6, square: bool = False) -> None:
        """Round plated through-hole pad."""
        shape = "rect" if square else "circle"
        self.items.append(f'(pad "{num}" thru_hole {shape} (at {at[0]:.3f} {at[1]:.3f}) (size {size} {size}) '
                          f'(drill {drill}) (layers "*.Cu" "*.Mask") {u()})')

    def slot(self, num: str, at: Pt, drill: Pt, size: Pt) -> None:
        """Oval plated pad for a flat pin."""
        self.items.append(f'(pad "{num}" thru_hole oval (at {at[0]:.3f} {at[1]:.3f}) (size {size[0]} {size[1]}) '
                          f'(drill oval {drill[0]} {drill[1]}) (layers "*.Cu" "*.Mask") {u()})')

    def npth(self, at: Pt, drill: float) -> None:
        """Unplated hole."""
        self.items.append(f'(pad "" np_thru_hole circle (at {at[0]:.3f} {at[1]:.3f}) (size {drill} {drill}) '
                          f'(drill {drill}) (layers "*.Cu" "*.Mask") {u()})')

    def save(self, ref_at: Pt, val_at: Pt) -> None:
        """Write the .kicad_mod and copy its 3D model next to the library."""
        def prop(key: str, val: str, at: Pt, layer: str, hide: bool = False) -> str:
            return (f'(property "{key}" "{val}" (at {at[0]:.3f} {at[1]:.3f} 0) (layer "{layer}") '
                    f'{"(hide yes) " if hide else ""}{u()} (effects (font (size 1 1) (thickness 0.15))))')
        text = (f'(footprint "{self.name}" (version 20241229) (generator "IsoTherm_make_fp") (layer "F.Cu") '
                f'(descr "{self.descr}") '
                f'{prop("Reference", "REF**", ref_at, "F.SilkS")} {prop("Value", self.name, val_at, "F.Fab")} '
                f'{prop("Datasheet", "", (0, 0), "F.Fab", True)} {prop("Description", self.descr, (0, 0), "F.Fab", True)} '
                f'(attr through_hole) {" ".join(self.items)} '
                f'(model "${{KIPRJMOD}}/lib/3d/{self.model}" (offset (xyz {self.offset[0]} {self.offset[1]} {self.offset[2]})) '
                f'(scale (xyz 1 1 1)) (rotate (xyz {self.rotate[0]} {self.rotate[1]} {self.rotate[2]}))))')
        with open(os.path.join(PRETTY, f"{self.name}.kicad_mod"), "w") as fh:
            fh.write(text)
        if not self.vendor:     # vendor models are copied into lib/3d by hand
            shutil.copy(os.path.join(MECH, self.model), os.path.join(MODELS, self.model))


def holder_marks(fp: Fp, a: "tr.AShape", face: float) -> None:
    """Silk outline and M3 screw holes for both rounded-A holders, inner faces at +-face."""
    half_w = a.foot_y + a.foot_w / 2
    for s in (-1, 1):
        x0, x1 = s * face, s * (face + a.thick)
        fp.rect((min(x0, x1), -half_w), (max(x0, x1), half_w), "F.SilkS")
        fp.rect((min(x0, x1), -half_w), (max(x0, x1), half_w), "F.Fab", 0.1)
        for y in (-a.foot_y, a.foot_y):
            fp.npth((s * (face + a.thick / 2), y), 3.2)   # M3 screw from below into the insert


def optical() -> None:
    """LED and phototransistor in their tube: pads 1 A, 2 K (LED, -X end), 3 C, 4 E (sensor, +X end)."""
    a = ol.A
    fp = Fp("OptoLink_TSAL6200_BPW85C_100mm", "Optical link through a 100 mm acrylic tube, rounded-A holders, M3 inserts",
            "optical_link_assembly.step")
    holder_marks(fp, a, ol.FACE)
    x = ol.FACE + a.thick + 3.0
    p = ol.SPREAD / 2
    # pad 1 (square) = TSAL6200 anode, its long lead; pad 3 (square) = BPW85C collector, its short lead (datasheets)
    for num, at in (("1", (-x, -p)), ("2", (-x, p)), ("3", (x, -p)), ("4", (x, p))):
        fp.pad(num, at, 1.0, 2.5, square=num in ("1", "3"))
    r = ol.TUBE_OD / 2
    fp.line((-ol.FACE, -r), (ol.FACE, -r), "F.Fab", 0.1)
    fp.line((-ol.FACE, r), (ol.FACE, r), "F.Fab", 0.1)
    half_w = a.foot_y + a.foot_w / 2 + 0.5
    fp.rect((-x - 1.75, -half_w), (x + 1.75, half_w), "F.CrtYd", 0.05)
    fp.circle((-x - 2.2, -p), 0.2, "F.SilkS", 0.1, True)
    fp.save((0, -half_w - 1.5), (0, half_w + 1.5))


def transformer() -> None:
    """Rod transformer: primary (-X) pads 1 start, 2 finish; secondary (+X) pads 3 start, 4 finish."""
    a = tr.A
    fp = Fp("RodTransformer_100mm", "Ferrite rod transformer, coils 100 mm apart, rounded-A holders, M3 inserts",
            "rod_transformer_assembly.step")
    holder_marks(fp, a, tr.FACE)
    (xs, ys, _), (_, yf, _) = tr.wire_route(tr.COIL_GAP / 2)
    for num, at in (("1", (-xs, -ys)), ("2", (-xs, -yf)), ("3", (xs, -ys)), ("4", (xs, -yf))):
        fp.pad(num, at, 1.0, 2.5, square=num in ("1", "3"))
    for s in (-1, 1):
        x0, x1 = s * tr.COIL_GAP / 2, s * (tr.COIL_GAP / 2 + tr.BOB_L)
        fp.rect((min(x0, x1), -tr.FLANGE_D / 2), (max(x0, x1), tr.FLANGE_D / 2), "F.Fab", 0.1)
    half_w = a.foot_y + a.foot_w / 2 + 0.5
    x = tr.FACE + a.thick + 0.5
    fp.rect((-x, -half_w), (x, half_w), "F.CrtYd", 0.05)
    fp.circle((-xs, -ys - 2.2), 0.2, "F.SilkS", 0.1, True)
    fp.save((0, -half_w - 1.5), (0, half_w + 1.5))


# Labfacility miniature type K PCB socket, maker's model XE-1139-001.STEP: body 20.5 x 16.6 x 8 mm, plug face at
# its x = 0, two 1.3 mm pins 7.9 mm apart at x = -16.25, the wider blade (K-) on its -y side, PCB at its z = -4.
TK_PITCH, TK_PIN, TK_W, TK_L, TK_PIN_X = 7.9, 1.3, 16.6, 20.5, 16.25


def typek() -> None:
    """Miniature type K socket: pad 1 K+, pad 2 K-, plug face towards +Y (the board edge)."""
    fp = Fp("TypeK_Miniature_Socket_PCB", "Labfacility miniature type K PCB socket (IM-K-PCB), maker's 3D model",
            "XE-1139-001.STEP", offset=(0, -TK_PIN_X, 4.0), rotate=(0, 0, 90), vendor=True)
    for num, x in (("1", TK_PITCH / 2), ("2", -TK_PITCH / 2)):
        fp.pad(num, (x, 0), TK_PIN + 0.3, 2.6, square=num == "1")
    w, top, bottom = TK_W / 2, -(TK_L - TK_PIN_X), TK_PIN_X      # body seen from above, in footprint y
    fp.rect((-w, top), (w, bottom), "F.SilkS")
    fp.rect((-w, top), (w, bottom), "F.Fab", 0.1)
    fp.line((-w + 1, bottom - 1), (w - 1, bottom - 1), "F.Fab", 0.1)   # plug face
    fp.rect((-w - 0.5, top - 0.5), (w + 0.5, bottom + 0.5), "F.CrtYd", 0.05)
    fp.circle((TK_PITCH / 2, -2.2), 0.2, "F.SilkS", 0.1, True)
    fp.save((0, top - 1.5), (0, bottom + 1.5))


if __name__ == "__main__":
    os.makedirs(PRETTY, exist_ok=True)
    os.makedirs(MODELS, exist_ok=True)
    optical()
    transformer()
    typek()
    print(sorted(os.listdir(PRETTY)))
