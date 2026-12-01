#!/usr/bin/env python3
"""Regenerate the poster light-figure data extract from the raw sensor tower files.

This reproduces, exactly, the midday-mean photosynthetically active radiation
values plotted in the poster's canopy-to-understory light figure. Pure standard
library (no numpy) so it runs anywhere.

Method (identical to the figure code):
  - For each tower, read the raw file's data rows (those whose first field
    starts with a 4-digit year).
  - Keep only the sensor-height columns present for that tower.
  - Keep only midday timestamps: hour in 10, 11, 12, 13, 14 (10:00 to 14:59).
  - Treat -9999 and blank as null; average the remaining values per height
    (null-skipping mean).
  - Units: micromoles per square metre per second.

Run:  python3 _generate_traceback.py
Writes: poster_light_figure_data.csv  and  poster_light_figure_data_wide.csv
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "PAR_light_SQ-110")

HEIGHTS_CM = [100, 300, 700, 1300, 2000]
MIDDAY_HOURS = {"10", "11", "12", "13", "14"}

# tower display name, raw file, number of sensor-height columns
TOWERS = [
    ("NE",    "RFD1",        5),
    ("NW",    "RFD18.2.csv", 4),
    ("South", "RFD5.csv",    5),
]


def midday_means(path, n):
    """Return list of midday-mean PAR values (one per sensor height) and the
    column header names, plus a count of midday rows used."""
    with open(path, "r") as fh:
        rows = [line.rstrip("\n") for line in fh if line.strip()]
    hi = next(i for i, r in enumerate(rows) if r.startswith("DateTime"))
    header = rows[hi].split(",")
    col_names = header[1:1 + n]

    sums = [0.0] * n
    counts = [0] * n
    midday_rows = 0
    for r in rows[hi + 1:]:
        p = r.split(",")
        if not p[0][:4].isdigit():
            continue
        hour = p[0][11:13]          # "2026/06/18 10:00" -> "10"
        if hour not in MIDDAY_HOURS:
            continue
        midday_rows += 1
        for j in range(n):
            v = p[1 + j] if 1 + j < len(p) else ""
            if v in ("", "-9999"):
                continue
            sums[j] += float(v)
            counts[j] += 1
    means = [sums[j] / counts[j] if counts[j] else float("nan") for j in range(n)]
    return means, col_names, midday_rows


def main():
    long_rows = []
    wide = {}   # height_cm -> {tower: value}
    for tower, fn, n in TOWERS:
        means, col_names, midday_rows = midday_means(os.path.join(RAW, tower, fn), n)   # raw/PAR_light_SQ-110/<tower>/
        print(f"{tower:5s} ({fn})  midday rows used = {midday_rows}")
        for k in range(n):
            cm = HEIGHTS_CM[k]
            val = round(means[k], 4)
            long_rows.append({
                "tower": tower,
                "sensor_height_cm": cm,
                "sensor_height_m": cm / 100,
                "midday_mean_PAR_umol_m2_s": val,
                "source_file": fn,
                "source_column": col_names[k],
            })
            wide.setdefault(cm, {})[tower] = val
            print(f"    {cm:>5} cm ({cm/100:>2.0f} m)  PAR = {val}")

    # tidy / long form (best for Datawrapper)
    with open(os.path.join(HERE, "poster_light_figure_data.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[
            "tower", "sensor_height_cm", "sensor_height_m",
            "midday_mean_PAR_umol_m2_s", "source_file", "source_column"])
        w.writeheader()
        w.writerows(long_rows)

    # wide form (one row per height, one column per tower — quick Excel line chart)
    with open(os.path.join(HERE, "poster_light_figure_data_wide.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sensor_height_cm", "sensor_height_m", "NE", "NW", "South"])
        for cm in HEIGHTS_CM:
            row = wide.get(cm, {})
            w.writerow([
                cm, cm / 100,
                row.get("NE", ""), row.get("NW", ""), row.get("South", ""),
            ])
    print("\nWrote poster_light_figure_data.csv and poster_light_figure_data_wide.csv")


if __name__ == "__main__":
    main()
