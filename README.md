# IsoTherm

Reads a type K thermocouple sitting at up to 25 kV. An HV board floats with the thermocouple, gets its power
through a ferrite rod transformer and sends readings over light down an acrylic tube; an LV board turns them into
CAN and a synthetic type K output for ordinary instruments.

Everything is in [`hw/`](hw/README.md): the KiCad project, BOM, pin assignments and the 3D-printed parts.
