# Snowmelt runoff model for the upper Beas basin

A Python version of the Snowmelt Runoff Model (SRM), built as an educational project in
the final year of a B.Tech in Civil Engineering at Punjab Engineering College, Chandigarh.

The project estimates the daily flow of the Beas River at Pandoh Dam, in the Western
Himalaya, from temperature, rainfall and satellite snow cover for 2014 to 2020. It was
first done by hand in WinSRM, one year at a time. Because SRM is one equation applied day
after day, the same work can be automated in Python.

![Measured and computed flow in 2020, a validation year](docs/results/beas-2020.png)

## Results

| Period | Mean R² |
|---|---|
| Calibration, 2014 to 2018 | 0.73 |
| Validation, 2019 and 2020 | 0.77 |

With the same inputs, the Python model matches WinSRM's daily flow to within 2 m³/s for the
three years whose saved files match the saved run. [docs/RESULTS.md](docs/RESULTS.md) has every year,
the plots, the parameters and the limits.

## Data is not included

The daily river flow records belong to the Bhakra Beas Management Board (BBMB) and the
rainfall to the India Meteorological Department (IMD), so neither is published here. Only
plots and summary figures are shown. [docs/DATA.md](docs/DATA.md) lists what the full study
needs.

## Try it

```
pip install -r requirements.txt
python run.py demo
python -m pytest
```

The demo creates synthetic weather and flow, calibrates the model and saves a plot in
`output/`. It is made-up data and not a result for the Beas River.

With the original spreadsheets, the full study is one command. It refuses to write its
results inside this repository.

```
python run.py all --data "path/to/spreadsheets" --out "path/to/private/results"
```

## How the model works

The basin is split into nine elevation bands between 840 m and 6550 m. Each day, for each
band, the model works out how much snow melts and how much rain runs off, then blends that
water with the previous day's river flow:

```
Q[n+1] = sum of (Cs*a*T*S + Cr*P) * A * (10000/86400) * (1 - k) + Q[n]*k
k      = x * Q[n]^(-y)
```

| Symbol | Meaning |
|---|---|
| Q | river flow, m³/s |
| T | degree-days above 0 °C |
| S | fraction of the band covered by snow |
| P | rainfall, cm |
| A | area of the band, km² |
| a | degree-day factor, cm of melt per °C per day |
| Cs, Cr | share of snowmelt and rain that reaches the river |
| k, x, y | recession: how slowly the river falls when no water is added |

## What the full study does

1. **Compile.** Reads the snow, rain, temperature, parameter and flow spreadsheets into
   one daily table and stops if there are gaps.
2. **Check against WinSRM.** Runs the saved WinSRM parameters through the Python model and
   compares the two day by day.
3. **Calibrate automatically.** Finds ten parameters for each year from 2014 to 2018 with
   differential evolution, instead of trial and error.
4. **Validate.** Tests the average of those parameters on 2019 and 2020, which were not
   used for calibration. It also runs all seven years without a break, which WinSRM cannot.

## Limits

- Glacier melt is not modelled separately.
- Temperature comes from one base station, adjusted for height at a fixed rate.
- WinSRM's faster recession after heavy rain was inferred from its output. It is described
  in `srm/engine.py`.

## Files

| Path | Purpose |
|---|---|
| `run.py` | command line |
| `srm/engine.py` | the SRM equation, lag and recession |
| `srm/calibrate.py` | automatic calibration |
| `srm/compile_data.py` | reads the original spreadsheets |
| `srm/winsrm_report.py` | reads WinSRM's text reports |
| `srm/demo.py` | synthetic data |
| `tests/` | checks, including one day worked out by hand |

## Reference

Martinec, J., Rango, A. and Roberts, R. *Snowmelt Runoff Model (SRM) User's Manual*.
