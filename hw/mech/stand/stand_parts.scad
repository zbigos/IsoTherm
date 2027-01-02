// IsoTherm stand: parameters and parts. Included by isotherm_stand.scad.
// All X/Y numbers are KiCad layout coordinates (mm, Y pointing down, from IsoTherm.kicad_pcb);
// the top file mirrors Y so the model matches the board seen from the top. Z = 0 is the base plate.

/* ---- taken from the layout (source of truth) ---- */
hv_board  = [[15, 32.5], [90, 132.5]];      // HV board Edge.Cuts rectangle (min, max)
lv_board  = [[215, 32.5], [290, 132.5]];    // LV board Edge.Cuts rectangle
hv_holes  = [[19, 36.5], [86, 36.5], [19, 128.5], [86, 128.5]];     // H4 H5 H3 H2 (M3, no pad)
lv_holes  = [[219, 36.5], [286, 36.5], [219, 128.5], [286, 128.5]]; // H8 H7 H9 H6 (M3, no pad)
hv_bond   = [69.25, 36.5];                  // H1: HV bond ring-lug pad, NOT a mounting hole
pcb_t     = 1.6;                            // board thickness

/* ---- heights ---- */
deck_z    = 100;   // underside of both boards above the base plate = air gap HV board -> base plate
standoff  = 12;    // boss height above the rails; tallest bottom feature is ~3 mm (M3 head of the
                   // tube-holder screws), so >= 6 mm clear of everything under the boards
rail_h    = 20;    // rail depth (fins included at the bottom edge)
rail_w    = 10;    // rail / wall / cross-member width
z_rt      = deck_z - standoff;   // rail top
z_rb      = z_rt - rail_h;       // rail bottom = top of the tower walls where the bridge laps on

/* ---- M3 heat-set inserts (board screws and bridge-to-tower joint) ---- */
insert_d     = 4.0;   // insert bore diameter (typical M3 x 5.7 insert; check the insert's datasheet)
insert_depth = 5.7;   // insert bore depth
tip_depth    = 4;     // extra Ø3.2 hole below the insert for the screw tip
boss_d       = 9;     // boss diameter round each insert (2.5 mm wall)

/* ---- creepage fins on the bridge (gap between the boards) ---- */
fin_n     = 8;     // number of fins on each rail
fin_pitch = 12;    // fin spacing along X
fin_x0    = 104;   // first fin centre X (HV board edge is at 90)
fin_h     = 6;     // fin height beyond the rail core on every side: each fin adds 2 x fin_h of creepage
fin_t     = 3;     // fin thickness
fin_zone  = [fin_x0 - fin_pitch / 2, fin_x0 + (fin_n - 0.5) * fin_pitch];  // X range of the necked core

/* ---- bridge / tower split (both fit a 250 x 210 bed) ---- */
rail_y    = [36.5, 128.5];   // rails run under the hole rows
bridge_x  = [13, 238];       // bridge part X extent: HV cradle, finned bridge, LV lap end
tower_x   = [195, 291];      // tower X extent
lap_x     = 238;             // tower walls are low (z_rb) up to here, full height (z_rt) after
cross_x_b = [19, 86, 219];   // cross members on the bridge part
cross_x_t = [219, 286];      // full-height cross walls in the tower
joints    = [[219, 60], [219, 105], [230, 36.5], [230, 128.5]];  // M3 bridge->tower, >= 129 mm from HV board

/* ---- foot plate and base-plate grid ---- */
grid      = 50;                       // base plate grid pitch
grid_x    = [177.5, 227.5, 277.5];    // foot hole X (50 mm apart, >= 87 mm right of the HV board)
grid_y    = [7.5, 157.5];             // foot hole Y (150 mm apart, outside the board outline: reachable)
foot_t    = 6;                        // foot plate thickness
foot_rect = [[170, 0], [291, 165]];   // foot plate outline
clear_d   = 3.4;                      // base-plate screw through hole
cbore_d   = 6.5;                      // counterbore for the M3 socket head, from the top
cbore_h   = 3.2;                      // counterbore depth (head sits flush)

$fn = 40;

// axis-aligned box from corner a to corner b
module box(a, b) { translate(a) cube(b - a); }

// heat-set insert bore (with screw-tip hole) going down from z
module insert_bore(p, z) {
    translate([p[0], p[1], z - insert_depth]) cylinder(d = insert_d, h = insert_depth + 1);
    translate([p[0], p[1], z - insert_depth - tip_depth]) cylinder(d = 3.2, h = tip_depth + 1);
}

// through hole with a counterbore from the top; plate spans z0..z1
module cbore_hole(p, z0, z1, depth = cbore_h) {
    translate([p[0], p[1], z0 - 1]) cylinder(d = clear_d, h = z1 - z0 + 2);
    translate([p[0], p[1], z1 - depth]) cylinder(d = cbore_d, h = depth + 1);
}

// board boss with insert, from the rail top to the board underside
module boss(p) {
    difference() {
        translate([p[0], p[1], z_rt - 1]) cylinder(d = boss_d, h = deck_z - z_rt + 1);
        insert_bore(p, deck_z);
    }
}

// one rail: full section outside the fin zone, necked core with fins inside it
module rail(y) {
    difference() {
        box([bridge_x[0], y - rail_w / 2, z_rb], [bridge_x[1], y + rail_w / 2, z_rt]);
        box([fin_zone[0], y - rail_w, z_rb - 1], [fin_zone[1], y + rail_w, z_rb + fin_h]);
    }
    for (i = [0 : fin_n - 1])
        box([fin_x0 + i * fin_pitch - fin_t / 2, y - rail_w / 2 - fin_h, z_rb],
            [fin_x0 + i * fin_pitch + fin_t / 2, y + rail_w / 2 + fin_h, z_rt + fin_h]);
}

// Part 1: HV cradle + finned bridge + LV lap end (carries the H8/H9 bosses)
module bridge() {
    difference() {
        union() {
            for (y = rail_y) rail(y);
            for (x = cross_x_b)
                box([x - rail_w / 2, rail_y[0], z_rb], [x + rail_w / 2, rail_y[1], z_rt]);
        }
        for (j = joints) cbore_hole(j, z_rb, z_rt, rail_h - 8);   // 8 mm clamped under each head
        for (p = concat(hv_holes, [lv_holes[0], lv_holes[2]])) insert_bore(p, deck_z);
    }
    for (p = concat(hv_holes, [lv_holes[0], lv_holes[2]])) boss(p);
}

// side-wall / cross-wall window
module window(a, b) { box(a, b); }

// Part 2: LV tower on the grid foot plate (carries the H7/H6 bosses)
module tower() {
    difference() {
        union() {
            box([foot_rect[0][0], foot_rect[0][1], 0], [foot_rect[1][0], foot_rect[1][1], foot_t]);
            for (y = rail_y) {   // side walls: low under the lap, full height after it
                box([tower_x[0], y - rail_w / 2, 0], [lap_x, y + rail_w / 2, z_rb]);
                box([lap_x, y - rail_w / 2, 0], [tower_x[1], y + rail_w / 2, z_rt]);
            }
            box([cross_x_t[0] - rail_w / 2, rail_y[0], 0], [cross_x_t[0] + rail_w / 2, rail_y[1], z_rb]);
            box([cross_x_t[1] - rail_w / 2, rail_y[0], 0], [cross_x_t[1] + rail_w / 2, rail_y[1], z_rt]);
        }
        for (gx = grid_x, gy = grid_y) cbore_hole([gx, gy], 0, foot_t);
        for (j = joints) insert_bore(j, z_rb);
        for (p = [lv_holes[1], lv_holes[3]]) insert_bore(p, deck_z);
        // material-saving windows (flat tops are <= 32 mm bridges)
        box([178, 47, -1], [212, 118, foot_t + 1]);
        box([226, 47, -1], [279, 118, foot_t + 1]);
        for (y = rail_y) {
            box([245, y - rail_w / 2 - 1, 14], [277, y + rail_w / 2 + 1, z_rb - 8]);
        }
        for (x = cross_x_t, w = [[48, 80], [85, 117]]) box([x - rail_w, w[0], 14], [x + rail_w, w[1], z_rb - 14]);
    }
    for (p = [lv_holes[1], lv_holes[3]]) boss(p);
    for (x = [202.5, 252.5], s = [-1, 1]) gusset(x, s);
}

// triangular buttress from a side wall out over the foot plate ear (s = -1 outer top, +1 outer bottom)
module gusset(x, s) {
    y0 = s < 0 ? rail_y[0] - rail_w / 2 : rail_y[1] + rail_w / 2;
    y1 = s < 0 ? foot_rect[0][1] + 14 : foot_rect[1][1] - 14;
    hull() {
        box([x - 2.5, min(y0, y1), 0], [x + 2.5, max(y0, y1), foot_t]);
        box([x - 2.5, s < 0 ? y0 - 0.1 : y0, 0], [x + 2.5, s < 0 ? y0 : y0 + 0.1, 45]);
    }
}
