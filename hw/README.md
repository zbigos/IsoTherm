# IsoTherm hardware

Reads a type K thermocouple sitting at up to 25 kV and hands the reading to ordinary instruments on the ground side.
Two boards, held together by 3D-printed parts:

- **HV side** floats at the thermocouple's potential. A MAX31856 reads the thermocouple and an STM32F103CBT6
  sends the readings over an IR LED (TSAL6200) down an acrylic tube to a phototransistor (BPW85C). Power comes
  in through a ferrite rod transformer, rectified by four PMEG4010EH Schottkys, then a buck to 4 V and an LDO to 3.3 V.
- **LV side** takes 12 V, drives the transformer primary and receives the optical link on a second STM32F103CBT6.
  It reports over CAN (TCAN330) and puts out a synthetic type K voltage (DAC8565) on a type K socket, with a
  TMP117 at that socket for cold-junction compensation.

| Path | What |
|---|---|
| `IsoTherm.kicad_pro`, `*.kicad_sch`, `IsoTherm.kicad_pcb` | KiCad 10 project: 4 A4 sheets and the layout |
| `IsoTherm.pdf` | the schematic |
| `bom.py`, `bom/` | bill of materials (CSV and Markdown), made from the schematic |
| `pinout/` | both MCUs' pin assignments as [stm32-pinout-tools](https://github.com/zbigos/stm32-pinout-tools) design files |
| `lib/` | project parts: optical link, rod transformer, type K socket, UCC27282 (symbols, footprints, 3D) |
| `mech/` | CadQuery scripts and STEPs of the tube holders, bobbins and end plugs (3D printed) |
| `mech/stand/` | OpenSCAD plate with standoffs (M3 inserts), print one per board; M3 screws to a 50 mm grid base plate |
| `gen/` | the generator the first schematic came from; the sheets are edited by hand since |

Most parts come from [gigalib](https://github.com/zbigos/kicad-gigalib): run its `tools/sync_kicad.py` to register
its libraries with KiCad.

## Sheets

1. **Root**: the two boards' sheets.
2. **HV side**: rectifier and tuning capacitor C2, buck U3 and LDO U5, MAX31856 U1 on SPI1, STM32 U4 driving the
   IR LED from PA2 (USART2 TX), status LED on PB0, SWD on J2, HV bond (H1, R7, GDT1), test points VRAW_HV and GND_HV.
3. **LV MCU and power**: 12 V in on J3 with reverse and surge protection, buck U6 and LDO U8, STM32 U7 with an
   8 MHz oscillator into OSC_IN, optical receiver U2B on PA10 (USART1 RX), CAN on J6, TMP117, status LED on PB0,
   SWD on J7, test point OPT_RX.
4. **LV I/O**: DAC8565 on SPI2 to the fake type K output J5, and the coil drive.

## Coil drive

U13 (UCC27282) drives a half-bridge of two BSZ063N04LS6 from +12 V. Its high-side input is TIM1 CH1 on PA8 and its
low-side input TIM1 CH1N on PA7 (TIM1 partial remap; the default CH1N pin PB13 is the DAC clock). The switch node
goes through C44 (15 nF C0G) into the primary of T1, and back through R31 (0.1 Ω, 100 mV/A at TP3) to ground.
C45 and C46 are unfitted 1206 C0G pads in parallel with C44 for tuning the resonance. Test points SW and I_PRI are
for the scope.

## HV bond

H1 is a ring-lug pad for a lead to the HV conductor next to the thermocouple. R7 (Vishay VR37 1M) holds GND_HV
at that potential; GDT1 (Bourns GDT25-23, 230 V) across it fires on fast steps (600 V at 1 kV/us), so R7 never sees
more than that at switch-on or an arc.

## BOM

```sh
python3 bom.py                 # --kicad-cli "<command>" if kicad-cli is not on PATH
```

writes `bom/IsoTherm_bom.csv` and `bom/IsoTherm_bom.md`. Parts whose symbols carry no manufacturer part number are
filled in from a table in `bom.py`; T1 and U2 are printed assemblies and are broken down at the end of the BOM.
Stock has not been checked.

## Pinout check

```sh
stm32pinout design hw/pinout/lv.yaml
stm32pinout design hw/pinout/hv.yaml
```

Each file locks every pin the schematic uses; the planner fails if they can't all coexist.

## Open points

- The IR LED is sunk by PA2 through R3 (1 kΩ), about 1.5 mA. The longer optical path needs a transistor drive at
  about 50 mA.
- TSAL6200 / BPW85C dimensions in the models are estimates; check against the datasheets.
- BPW85C: some distributors list it as being discontinued (TEFT4300 is a candidate).
