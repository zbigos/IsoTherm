// IsoTherm board plate: a flat plate with four standoffs the board screws into (M3 heat-set inserts), held to a
// base plate by M3 screws on a 50 mm grid. Both boards are 75 x 100 mm with the same hole pattern and sit 200 mm
// apart in the layout, so print this twice: one per board, four grid squares apart.
$fn = 48;

board = [75, 100];        // board outline (mm)
hole_inset = 4;           // board mounting holes are this far in from each edge (H2-H9)
margin = 4;               // plate edge beyond the board outline
thickness = 4;            // plate thickness
standoff_h = 8;           // standoff height above the plate: room for the holder screw heads under the board
standoff_d = 8;           // standoff diameter
insert_d = 4.0;           // M3 heat-set insert bore
insert_depth = 5.7;       // insert bore depth, from the standoff top
grid = 50;                // base plate grid pitch
grid_holes = [for (x = [-1, 1], y = [-1, 1]) [x, y] * grid / 2];   // one grid square, centred under the board
screw_d = 3.4;            // M3 clearance hole to the base plate; the heads sit on the plate under the board

plate = board + 2 * [margin, margin];
holes = [for (sx = [-1, 1], sy = [-1, 1]) [sx * (board.x / 2 - hole_inset), sy * (board.y / 2 - hole_inset)]];

difference() {
    union() {
        translate([-plate.x / 2, -plate.y / 2, 0]) cube([plate.x, plate.y, thickness]);
        for (p = holes) translate([p.x, p.y, 0]) cylinder(d = standoff_d, h = thickness + standoff_h);
    }
    for (p = holes) translate([p.x, p.y, thickness + standoff_h - insert_depth]) cylinder(d = insert_d, h = insert_depth + 1);
    for (p = grid_holes) translate([p.x, p.y, -1]) cylinder(d = screw_d, h = thickness + 2);
}
