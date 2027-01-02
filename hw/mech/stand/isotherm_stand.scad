// IsoTherm stand, top file. Two printed parts (each fits a 250 x 210 bed):
//   bridge: HV cradle (H2-H5) + finned bridge + LV lap end (H8, H9), one piece, no metal in between
//   tower:  LV tower (H6, H7) on a foot plate with 6 base-plate holes on the 50 mm grid
// The bridge laps onto the tower and is held by 4 M3 screws into inserts, all >= 129 mm from the HV board.
// Render one part for printing:  openscad -D 'part="bridge"' -o bridge.stl isotherm_stand.scad
include <stand_parts.scad>

part        = "all";   // "all" (assembly), "bridge" or "tower"
show_boards = true;    // preview only: translucent boards, tubes and holders from the layout
show_grid   = true;    // preview only: the base plate's 50 mm grid under the stand

// KiCad Y points down: mirror so the model is seen like the layout from the top
module kicad() { mirror([0, 1, 0]) children(); }

// translucent stand-ins for the boards and the printed isolation parts (from mech/*.py)
module ghosts() {
    top = deck_z + pcb_t;                            // PCB top surface
    color([0.1, 0.5, 0.2, 0.45]) for (b = [hv_board, lv_board])
        box([b[0][0], b[0][1], deck_z], [b[1][0], b[1][1], top]);
    color([1, 0.85, 0, 0.9]) translate([hv_bond[0], hv_bond[1], deck_z - 4]) cylinder(d = 6.4, h = 10);
    // optical tube (10 mm, y 57.5) and transformer tube (20 mm, y 104.075), axes 30 mm above the PCB
    for (t = [[57.5, 10, 24, 104], [104.075, 20, 18, 101]]) {
        color([0.6, 0.85, 1, 0.5]) translate([152.5 - 104, t[0], top + 30]) rotate([0, 90, 0])
            cylinder(d = t[1], h = 208);
        for (s = [-1, 1]) color([0.9, 0.9, 0.85, 0.6])      // A-holders, thickness t[2], feet at +-t[3]
            translate([152.5 + s * t[3] - t[2] / 2, t[0] - 25, top]) cube([t[2], 50, 30]);
    }
    for (s = [-1, 1]) color([0.95, 0.55, 0.15, 0.7])       // bobbins
        translate([152.5 + s * 59, 104.075, top + 30]) rotate([0, 90, 0]) cylinder(d = 30, h = 18, center = true);
}

// base plate grid lines and points, aligned to the foot holes
module grid_view() {
    gx0 = grid_x[0] - 4 * grid; gy0 = grid_y[0] - grid;
    color([0.3, 0.3, 0.3]) for (i = [0 : 8]) {
        translate([gx0 + i * grid - 0.3, gy0, -1.5]) cube([0.6, 4 * grid, 1]);
        if (i <= 4) translate([gx0, gy0 + i * grid - 0.3, -1.5]) cube([8 * grid, 0.6, 1]);
    }
    color("red") for (i = [0 : 8], j = [0 : 4])
        translate([gx0 + i * grid, gy0 + j * grid, -1.5]) cylinder(d = 3.4, h = 1.2);
}

kicad() {
    if (part == "all" || part == "bridge") color([0.85, 0.85, 0.9]) bridge();
    if (part == "all" || part == "tower") color([0.75, 0.8, 0.95]) tower();
    if (part == "all" && show_boards && $preview) ghosts();
    if (part == "all" && show_grid && $preview) grid_view();
}
