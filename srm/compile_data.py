"""Read the original project spreadsheets into one tidy table.

The spreadsheets are NOT part of this repository. They include discharge records from the
Bhakra Beas Management Board (BBMB), which must not be published. See docs/DATA.md.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

YEARS = range(2014, 2021)
ZONES = range(1, 10)
SNOW = {2014: ("2014-Snow.xlsx", "Sheet3"), 2015: ("2015_SNOW.xlsx", "Sheet3"),
        2016: ("2016_snow.xlsx", "Sheet3"), 2017: ("2017_Snow.xlsx", "Sheet3"),
        2018: ("2018_Snow.xlsx", "Sheet3"),
        2019: ("2019_Snow.xlsx", "Final Snow cover(2019)"),
        2020: ("2020_Snow.xlsx", "Final Snow cover(2020)")}
RAIN = {y: f"{y}-zonal.xlsx" for y in YEARS} | {2017: "2017_zonal.xlsx", 2018: "2018_zonal.xlsx"}
PARAMETERS = "SRM Parameter (2014-2020).xlsx"
DISCHARGE = ("discharge 2014-2020.xlsx", "Combined (2014-2020)")


def _rows(path, sheet):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return list(book[sheet].iter_rows(values_only=True))
    finally:
        book.close()


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _zone_block(rows, header, first_offset, n):
    """Values for zones 1-9 in the n rows that follow the row holding the zone numbers."""
    col = next(i for i, v in enumerate(rows[header]) if v == 1)
    block = [r[col:col + 9] for r in rows[header + first_offset:header + first_offset + n]]
    if len(block) != n or not all(_number(v) for r in block for v in r):
        raise ValueError("gaps in a zone table")
    return np.array(block, float)


def _find_zone_header(rows):
    for i, r in enumerate(rows[:12]):
        if 1 in r and tuple(r[r.index(1):r.index(1) + 9]) == tuple(range(1, 10)):
            return i
    raise ValueError("no row with zone numbers 1 to 9")


def compile_year(args):
    folder, year = Path(args[0]), args[1]
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    n = len(dates)
    out = {"Date": dates}

    rows = _rows(folder / SNOW[year][0], SNOW[year][1])
    snow = _zone_block(rows, _find_zone_header(rows), 1, n)
    rows = _rows(folder / RAIN[year], "Combined")
    rain = _zone_block(rows, _find_zone_header(rows), 2, n)
    for z in ZONES:
        out[f"S_Z{z}"] = np.clip(snow[:, z - 1], 0, 1)
        out[f"P_Z{z}"] = rain[:, z - 1]
        # Columns: station mean, adjustment, adjusted mean, adjusted mean with negatives set to 0
        rows = _rows(folder / f"{year}_beas_grid-mean_Temprature.xlsx", f"Zone{z}")
        temp = [r[2] for r in rows[3:] if _number(r[0])][:n]
        if len(temp) != n or not all(map(_number, temp)):
            raise ValueError(f"gaps in {year} zone {z} temperature")
        out[f"T_Z{z}"] = np.array(temp, float)

    rows = _rows(folder / PARAMETERS, f"{year} SRM PARA")
    col = rows[0].index("Lapse Rate")
    par = [r[col:col + 9] for r in rows[1:] if r[col] is not None]
    par = np.array((par + [par[-1]])[:n], float)  # the 2020 sheet is one day short
    for i, name in ((2, "a"), (3, "lag"), (4, "cs"), (5, "cr"), (6, "rca"), (7, "x"), (8, "y")):
        out[name] = par[:, i]
    return pd.DataFrame(out)


def compile_all(folder):
    """One row per day, 2014 to 2020, checked for gaps."""
    with ProcessPoolExecutor(max_workers=4) as pool:
        table = pd.concat(pool.map(compile_year, [(str(folder), y) for y in YEARS]),
                          ignore_index=True)
    rows = [r for r in _rows(Path(folder) / DISCHARGE[0], DISCHARGE[1])[1:] if _number(r[2])]
    flow = pd.Series([r[2] for r in rows], pd.to_datetime([r[1] for r in rows]), dtype=float)
    table["Q_obs"] = flow.reindex(table["Date"]).to_numpy()
    if table.isna().any().any():
        raise ValueError("the compiled table has gaps")
    return table


def arrays(table):
    """The model's view of a compiled table."""
    pick = lambda k: table[[f"{k}_Z{z}" for z in ZONES]].to_numpy(float)
    return {"T": pick("T"), "S": pick("S"), "P": pick("P"), "Q": table["Q_obs"].to_numpy(float),
            "months": table["Date"].dt.month.to_numpy(),
            "rca": table["rca"].to_numpy(float)}
