# Sensor tower data — raw traceback

This folder is the raw data-provenance archive for the Biosphere 2 rainforest
tower sensors used in Holly Steen's poster *"Accessible 3D Rainforest Monitoring,
from Canopy Structure to Individual Coffee-Plant Detection: A Quantified Operating
Envelope"* (Research Experiences for Undergraduates, 2026).

Its purpose: when someone asks *where the numbers came from*, this folder holds
(1) every raw sensor file exactly as provided, and (2) a documented extract that
reproduces the poster's light figure, so the chart can be rebuilt in Excel or
Datawrapper and line up exactly.

---

## Quick start (3 steps)

1. **Want to see the numbers behind the poster's light chart?** Open
   `poster_light_figure_data_wide.xlsx` (or the `.csv`). Each row is a sensor
   height; the NE / NW / South columns are the plotted values.
2. **Want to rebuild the chart?** Plot the three tower columns against
   `sensor_height_m`. It should match `poster_light_figure_REFERENCE.png` (a copy
   of the exact chart as printed on the poster).
3. **Want to know where a number came from?** Every plotted value traces to a raw
   file in `raw/PAR_light_SQ-110/<tower>/` and a named column — see the tables below.

---

## What is in here

```
sensor_towers/
├── README.md                          (this file — full manifest and method)
├── poster_light_figure_REFERENCE.png  (the light chart exactly as printed — compare your rebuild to this)
├── poster_light_figure_data_wide.xlsx (Excel-ready: one row per height, NE/NW/South columns)
├── poster_light_figure_data_wide.csv  (same, comma-separated)
├── poster_light_figure_data.csv       (tidy / long — best for Datawrapper)
├── _generate_traceback.py             (reproducible extractor; pure Python, no dependencies)
└── raw/
    ├── PAR_light_SQ-110/          light — Apogee SQ-110, micromoles per square metre per second
    │   ├── NE/                    RFD1 (poster), RFD3.csv (duplicate of RFD1)
    │   ├── NW/                    RFD18.2.csv (poster)
    │   ├── South/                 RFD5.csv (poster)
    │   ├── Mountain/              RFD2.csv, RFD2.2.csv (duplicate of RFD2)
    │   └── North_of_South/        RFD4.csv (700 cm sensor only)
    ├── global_radiation_CS300/   global radiation — CS300, watts per square metre
    ├── relative_humidity_HMP45/  relative humidity — HMP45, percent
    └── air_temperature/          air temperature — degrees Celsius
```

All raw files keep their original names. Sampling interval is 15 minutes.
Measurement window: **2026/06/18 through 2026/07/11**. In every raw file,
`-9999` and a blank cell mean "no reading" (null).

---

## The poster light figure — exactly which data, and how

The poster's canopy-to-understory light figure is the **only** chart built from
these tower sensors. It uses the **photosynthetically active radiation (SQ-110)**
files from three towers, and only the sensor-height columns:

| Tower | Raw file | Sensor heights used |
|---|---|---|
| NE | `raw/PAR_light_SQ-110/NE/RFD1` | 100, 300, 700, 1300, 2000 cm |
| NW | `raw/PAR_light_SQ-110/NW/RFD18.2.csv` | 100, 300, 700, 1300 cm (no 2000 cm sensor) |
| South | `raw/PAR_light_SQ-110/South/RFD5.csv` | 100, 300, 700, 1300, 2000 cm |

**Method (reproducible via `_generate_traceback.py`):** for each sensor-height
column, average all rows whose timestamp hour is 10, 11, 12, 13, or 14
(10:00 to 14:59 local, "midday"), skipping null values. Midday rows used:
NE 340, NW 480, South 346.

**Result — the plotted points (micromoles per square metre per second):**

| Height | NE | NW | South |
|---|---|---|---|
| 1 m (100 cm) | 99.5431 | 16.5491 | 5.0776 |
| 3 m (300 cm) | 121.4918 | 21.1654 | 21.2068 |
| 7 m (700 cm) | 236.4827 | 59.0454 | 27.7917 |
| 13 m (1300 cm) | 255.5878 | 37.7184 | 31.1528 |
| 20 m (2000 cm) | 313.4734 | — | 14.5925 |

The 1 m understory values (99.5 / 16.5 / 5.1) are the understory light numbers
stated on the poster. `poster_light_figure_data.csv` and its `_wide` companion
hold exactly these values.

**How to rebuild the chart:** the poster plots photosynthetically active
radiation on the x-axis and sensor height on the y-axis, one line per tower.
- Datawrapper: import `poster_light_figure_data.csv`, use a scatter/line with
  x = `midday_mean_PAR_umol_m2_s`, y = `sensor_height_m`, colour by `tower`.
- Excel: open `poster_light_figure_data_wide.csv`, plot NE / NW / South against
  `sensor_height_m` (swap the axes so height is vertical to match the poster).

---

## Honesty note on the light profile

The vertical profile is **not** strictly monotonic in the upper canopy: on NW the
brightest sensor is at 7 m (then it drops at 13 m), and on South the brightest is
at 13 m (then it drops at 20 m). This is expected on this site (mountain terrain
and glass-roof shading vary the upper canopy). The poster therefore does **not**
claim a smooth extinction curve and fits no curve. The robust, stated claim is the
**canopy-to-understory contrast**: the understory near 1 m is the darkest layer at
all three towers, receiving only 16 to 32 percent of each tower's brightest level.

---

## Full raw-file manifest

**Light — photosynthetically active radiation, Apogee SQ-110 (micromoles per square metre per second)**

| File | Tower | Heights (cm) | Note |
|---|---|---|---|
| `NE/RFD1` | NE | 100/300/700/1300/2000 | **used by poster light figure** |
| `NE/RFD3.csv` | NE | 100/300/700/1300/2000 | byte-identical duplicate of `RFD1` (not used; kept for completeness) |
| `NW/RFD18.2.csv` | NW | 100/300/700/1300 | **used by poster light figure** |
| `South/RFD5.csv` | South | 100/300/700/1300/2000 | **used by poster light figure** |
| `Mountain/RFD2.csv` | Mountain | 100/300/700/1300 | not on poster |
| `Mountain/RFD2.2.csv` | Mountain | 100/300/700/1300 | byte-identical duplicate of `RFD2.csv` |
| `North_of_South/RFD4.csv` | North-of-South tower on mountain | 700 only | single sensor; not on poster |

**Global radiation, CS300 (watts per square metre)** — not on poster

| File | Tower |
|---|---|
| `RFD6_CS300.csv` | Mountain |
| `RFD7.csv` | NE |
| `RFD8.csv` | NW |
| `RFD9.csv` | South |

**Relative humidity, HMP45 (percent)** — not on poster

| File | Tower |
|---|---|
| `RFD10_HMP45.csv` | Mountain |
| `RFD12H.csv` | NE |
| `RFD14.csv` | NW |
| `RFD16.csv` | South |

**Air temperature (degrees Celsius)** — not on poster

| File | Tower |
|---|---|
| `RFD11_Temp.csv` | Mountain |
| `RFD13.csv` | NE |
| `RFD15.csv` | NW |
| `RFD17.csv` | South |

---

## Provenance and disclosure

The sensor data are the author's own measurements from the Biosphere 2 rainforest
tower network (Apogee SQ-110 light, CS300 radiation, HMP45 humidity, and
temperature sensors). The poster figure code was written with assistance from
Claude Code (Anthropic); the data are the author's own, and every plotted value is
independently verifiable from the raw files in `raw/` using the method above and
the included `_generate_traceback.py` script.
