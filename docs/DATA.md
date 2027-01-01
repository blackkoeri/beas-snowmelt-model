# Data used by the full study

None of these files are in this repository.

| Input | Source | Detail |
|---|---|---|
| River flow at Pandoh Dam | Bhakra Beas Management Board (BBMB) | daily, **not for publication** |
| Rainfall | India Meteorological Department gridded data | daily, 0.25°, **not for publication** |
| Temperature | NASA POWER | daily mean, 0.5° |
| Snow cover | MODIS Terra/Aqua, PANGAEA 918198 | 8-day, 500 m, interpolated to daily |
| Elevation | ASTER GDEM and SRTM | used for the nine elevation bands |

To repeat the study, request the flow records from BBMB and download the rest from their
sources. `srm/compile_data.py` lists the spreadsheet names and layout it expects.

The compiled table has one row per day:

| Columns | Meaning |
|---|---|
| `Date` | day |
| `S_Z1` to `S_Z9` | snow-covered fraction of each band |
| `P_Z1` to `P_Z9` | rainfall in each band, cm |
| `T_Z1` to `T_Z9` | mean temperature in each band, °C |
| `a`, `cs`, `cr`, `rca`, `lag`, `x`, `y` | WinSRM parameters for that day |
| `Q_obs` | measured flow, m³/s (private) |
