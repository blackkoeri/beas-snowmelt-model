"""Automatic calibration, replacing WinSRM's trial and error.

Ten numbers per year: degree-day factor, critical temperature, and a snow and a rain
runoff coefficient for each season. Whole populations are simulated at once for speed.
"""
import numpy as np
from scipy.optimize import differential_evolution

from .engine import heavy_rain_days, route, water_input
from .metrics import r_squared, volume_difference

SEASONS = ["winter", "spring", "summer", "autumn"]
NAMES = ["a", "t_crit"] + [f"cs_{s}" for s in SEASONS] + [f"cr_{s}" for s in SEASONS]
BOUNDS = [(0.15, 0.90), (0.0, 2.0)] + [(0.10, 0.95)] * 4 + [(0.10, 0.90)] * 4


def season_index(months):
    return (np.asarray(months) % 12) // 3


class YearModel:
    """One period of input data, ready to be run with many parameter sets."""

    def __init__(self, data, area, x, y, lag_hours=18, rain_threshold=6.0):
        self.d, self.area, self.x, self.y = data, area, x, y
        self.lag, self.threshold = lag_hours, rain_threshold
        self.season = season_index(data["months"])

    def run(self, p):
        p = np.asarray(p, float)
        d = self.d
        s = self.season
        inflow, rain = water_input(d["T"], d["S"], d["P"], self.area, p[0], p[2:6][s],
                                   p[6:10][s], d["rca"], t_crit=p[1])
        return route(inflow, d["Q"][0], self.x, self.y, self.lag,
                     heavy_rain_days(rain, self.threshold))

    def score(self, p):
        q = self.run(p)
        obs = self.d["Q"]
        return (1 - r_squared(obs, q)) + 0.30 * (volume_difference(obs, q) / 100) ** 2


def calibrate(model, seed=42, maxiter=150, popsize=12):
    result = differential_evolution(model.score, BOUNDS, seed=seed, maxiter=maxiter,
                                    popsize=popsize, tol=1e-6, mutation=(0.5, 1.0),
                                    recombination=0.7, polish=True)
    return result.x, result
