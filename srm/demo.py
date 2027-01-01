"""Made-up weather, snow and river flow, so the model can be run without private data.

Nothing here is measured. The seasonal shapes are simple curves plus random noise, and the
"observed" flow is the model's own output with noise added.
"""
import numpy as np
import pandas as pd

from .basin import N_ZONES, ZONE_AREA_KM2, zone_temperature
from .engine import simulate

DEMO_X, DEMO_Y = 1.05, 0.05  # illustrative recession constants
DEMO_PARAMETERS = [0.5, 1.0, 0.5, 0.4, 0.6, 0.7, 0.3, 0.3, 0.6, 0.5]


def demo_table(start="2001-01-01", days=365, seed=1):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=days)
    doy = dates.day_of_year.to_numpy()
    season = np.sin(2 * np.pi * (doy - 105) / 365)
    T = zone_temperature(17 + 9 * season + rng.normal(0, 1.5, days))
    height = np.arange(N_ZONES) / (N_ZONES - 1)
    S = np.clip(1.6 * height - 0.15 - (0.5 + 0.1 * height) * season[:, None], 0, 1)
    wet = rng.random(days) < np.where((doy > 175) & (doy < 265), 0.55, 0.15)
    P = (wet * rng.exponential(0.8, days))[:, None] * rng.uniform(0.8, 1.2, (days, N_ZONES))
    table = {"Date": dates}
    for z in range(N_ZONES):
        table |= {f"T_Z{z + 1}": T[:, z], f"S_Z{z + 1}": S[:, z], f"P_Z{z + 1}": P[:, z]}
    table = pd.DataFrame(table)
    month = dates.month.to_numpy()
    table["rca"] = ((month >= 5) & (month <= 9)).astype(float)
    season_no = (month % 12) // 3
    p = np.array(DEMO_PARAMETERS)
    flow = simulate(T, S, P, ZONE_AREA_KM2, 50.0, DEMO_X, DEMO_Y, p[0], p[2:6][season_no],
                    p[6:10][season_no], table["rca"], t_crit=p[1])
    table["Q_obs"] = flow * rng.lognormal(0, 0.08, days)
    return table
