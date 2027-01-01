"""Read daily flow and melt tables from WinSRM text reports pasted into Excel."""
import calendar
import re
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

MONTHS = {m: i for i, m in enumerate(calendar.month_abbr) if m}
REPORTS = {y: f"{y} SRM FINAL RUN.xlsx" for y in range(2014, 2019)} | {
    2019: "2019 SRM FULL RUN.xlsx", 2020: "2020 SRM FULL RUN.xlsx"}


def _text_columns(path):
    book = openpyxl.load_workbook(path, data_only=True)
    for sheet in book:
        if sheet.title.startswith("Zone"):
            continue
        for column in sheet.iter_cols(values_only=True):
            lines = [v for v in column if isinstance(v, str) and len(v) > 12]
            if len(lines) > 50:
                yield lines


def _half_year(lines, start, year, width):
    """Rows of a six-month table. Short months leave blanks, so columns are matched by date."""
    months = [MONTHS[w] for w in lines[start].split()]
    found = {}
    for line in lines[start + 1:start + 50]:
        if line.lstrip().startswith(("T.", "Total")):
            break
        if "---" in line or not re.match(r"\s*\d{1,2}\s", line[:4] + " "):
            continue
        day, values = int(line[:3]), line[3:].split()
        here = [m for m in months if day <= calendar.monthrange(year, m)[1]]
        if len(values) != width * len(here):
            raise ValueError(f"unexpected row in WinSRM report: day {day}")
        for i, month in enumerate(here):
            found[pd.Timestamp(year, month, day)] = [float(v) for v in
                                                     values[i * width:(i + 1) * width]]
    return found


def read_report(folder, year):
    """Returns (daily measured and computed flow, {zone letter: daily melt and rain} or None)."""
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    flow, melt = None, None
    for lines in _text_columns(Path(folder) / REPORTS[year]):
        text = "\n".join(lines)
        period = re.search(r"Period:\s+01-01-(\d{4})", text)
        if not period or int(period[1]) != year:
            continue  # the 2018 workbook also holds a copy of a 2017 report
        daily, zones, zone = {}, {}, None
        for i, line in enumerate(lines[:-1]):
            named = re.search(r"Basin:.*Zone ([A-I])\b", line)
            zone = named[1] if named else zone
            if line.split()[:1] in (["Jan"], ["Jul"]):
                if "Measured" in lines[i + 1]:
                    daily |= _half_year(lines, i, year, 2)
                elif "M(1-S)" in lines[i + 1] and zone:
                    zones.setdefault(zone, {}).update(_half_year(lines, i, year, 3))
        if len(daily) == len(dates):
            flow = pd.DataFrame.from_dict(daily, "index", columns=["measured", "computed"])
        if len(zones) == 9 and all(len(z) == len(dates) for z in zones.values()):
            melt = {k: np.array([v[d] for d in dates]) for k, v in sorted(zones.items())}
    if flow is None:
        raise ValueError(f"no complete WinSRM flow table for {year}")
    return flow.reindex(dates), melt
