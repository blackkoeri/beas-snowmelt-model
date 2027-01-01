"""Command line for the snowmelt model.

    python run.py demo                                 made-up data, no downloads needed
    python run.py all --data FOLDER --out FOLDER       full study, needs the private data

The full study writes measured discharge into --out, so it refuses to write inside this
repository.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from srm import compile_data, winsrm_report
from srm.basin import ZONE_AREA_KM2
from srm.calibrate import NAMES, YearModel, calibrate
from srm.demo import DEMO_X, DEMO_Y, demo_table
from srm.engine import heavy_rain_days, route, simulate, CM_KM2_PER_DAY_TO_M3S
from srm.metrics import r_squared, volume_difference
from srm.plots import hydrograph

REPO = Path(__file__).resolve().parent
CALIBRATION_YEARS = [2014, 2015, 2016, 2017, 2018]
VALIDATION_YEARS = [2019, 2020]
# WinSRM's default is 6 cm. Its 2016 and 2018 reports match a 1 cm setting.
WINSRM_RAIN_THRESHOLD = {2016: 1.0, 2018: 1.0}


def scores(obs, sim):
    return {"R2": r_squared(obs, sim), "DV_percent": volume_difference(obs, sim)}


def reproduce_winsrm(table, folder, out):
    """Feed WinSRM's own parameters to the Python engine and compare day by day.

    'spreadsheets' starts from the input spreadsheets. 'report tables' starts from the melt
    and rain that WinSRM printed, which tests the routing when the saved inputs are not the
    ones used for that run.
    """
    rows = []
    for year, t in table.groupby(table["Date"].dt.year):
        d, first = compile_data.arrays(t), t.iloc[0]
        flow, melt = winsrm_report.read_report(folder, year)
        target = flow["computed"].to_numpy()
        threshold = WINSRM_RAIN_THRESHOLD.get(year, 6.0)
        a, cs, cr = (t[c].to_numpy() for c in ("a", "cs", "cr"))
        sims = {"spreadsheets": simulate(d["T"], d["S"], d["P"], ZONE_AREA_KM2, target[0],
                                         first["x"], first["y"], a, cs, cr, d["rca"],
                                         first["lag"], threshold)}
        if melt:
            m = np.stack(list(melt.values()), axis=1)  # days, zones, (melt, new snow, rain)
            depth = cs[:, None] * (m[:, :, 0] + m[:, :, 1]) + cr[:, None] * m[:, :, 2]
            rain = (m[:, :, 2] * ZONE_AREA_KM2).sum(1) / ZONE_AREA_KM2.sum()
            sims["report tables"] = route((depth * ZONE_AREA_KM2).sum(1) * CM_KM2_PER_DAY_TO_M3S,
                                          target[0], first["x"], first["y"], first["lag"],
                                          heavy_rain_days(rain, threshold))
        for source, sim in sims.items():
            gap = sim - target
            rows.append({"year": year, "started_from": source,
                         "rms_gap_m3s": np.sqrt(np.mean(gap ** 2)), "max_gap_m3s": abs(gap).max(),
                         "WinSRM_R2": r_squared(d["Q"], target), "Python_R2": r_squared(d["Q"], sim),
                         "WinSRM_DV": volume_difference(d["Q"], target),
                         "Python_DV": volume_difference(d["Q"], sim)})
        hydrograph(t["Date"], {"Measured": d["Q"], "WinSRM": target,
                               "Python": sims["spreadsheets"]},
                   f"{year}: same parameters in WinSRM and Python", out / f"winsrm_check_{year}.png")
    result = pd.DataFrame(rows)
    result.to_csv(out / "winsrm_check.csv", index=False)
    return result


def _calibrate_year(args):
    data, x, y = args
    model = YearModel(data, ZONE_AREA_KM2, x, y)
    best, info = calibrate(model)
    return best, bool(info.success)


def auto_calibrate(table, out):
    """Calibrate each of 2014-2018, then test their average parameters on 2019-2020."""
    x, y = table.iloc[0][["x", "y"]]
    years = {k: t for k, t in table.groupby(table["Date"].dt.year)}
    data = {k: compile_data.arrays(t) for k, t in years.items()}
    with ProcessPoolExecutor(max_workers=4) as pool:
        fits = dict(zip(CALIBRATION_YEARS, pool.map(
            _calibrate_year, [(data[k], x, y) for k in CALIBRATION_YEARS])))
    mean = np.mean([fits[k][0] for k in CALIBRATION_YEARS], axis=0)
    rows = []
    for year in CALIBRATION_YEARS + VALIDATION_YEARS:
        seen = year in CALIBRATION_YEARS
        p = fits[year][0] if seen else mean
        sim = YearModel(data[year], ZONE_AREA_KM2, x, y).run(p)
        rows.append({"year": year, "phase": "calibration" if seen else "validation",
                     **scores(data[year]["Q"], sim),
                     "converged": fits[year][1] if seen else "", **dict(zip(NAMES, p))})
        hydrograph(years[year]["Date"], {"Measured": data[year]["Q"], "Python": sim},
                   f"{year}: automatic calibration" if seen else
                   f"{year}: validation with average 2014-2018 parameters",
                   out / f"auto_{year}.png")
    result = pd.DataFrame(rows)
    result.to_csv(out / "auto_calibration.csv", index=False)

    full = compile_data.arrays(table)
    sim = YearModel(full, ZONE_AREA_KM2, x, y).run(mean)
    print("\n2014-2020 as one unbroken run, average parameters:",
          {k: round(float(v), 3) for k, v in scores(full["Q"], sim).items()})
    return result


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    table = demo_table()
    data = compile_data.arrays(table)
    model = YearModel(data, ZONE_AREA_KM2, DEMO_X, DEMO_Y)
    best, _ = calibrate(model, maxiter=60)
    sim = model.run(best)
    hydrograph(table["Date"], {"Made-up 'observed' flow": data["Q"], "Python SRM": sim},
               "Demo on synthetic data (not real measurements)", out / "demo_hydrograph.png")
    print("Demo on synthetic data:", {k: round(float(v), 3) for k, v in scores(data["Q"], sim).items()})
    print("Saved", out / "demo_hydrograph.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["demo", "all"])
    ap.add_argument("--data", type=Path, help="folder with the original spreadsheets")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.command == "demo":
        return demo(args.out or REPO / "output")
    if not args.data or not args.out:
        ap.error("all needs --data and --out")
    out = args.out.resolve()
    if out.is_relative_to(REPO):
        ap.error("--out must be outside this repository, because it will hold private data")
    out.mkdir(parents=True, exist_ok=True)
    table = compile_data.compile_all(args.data)
    table.to_csv(out / "compiled_2014_2020.csv", index=False)
    print(f"Compiled {len(table)} days, no gaps\n")
    print(reproduce_winsrm(table, args.data, out).round(3).to_string(index=False), "\n")
    print(auto_calibrate(table, out).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
