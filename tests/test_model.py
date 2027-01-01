import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from srm.basin import N_ZONES, ZONE_AREA_KM2, zone_temperature
from srm.calibrate import YearModel, season_index
from srm.compile_data import arrays
from srm.demo import DEMO_PARAMETERS, DEMO_X, DEMO_Y, demo_table
from srm.engine import heavy_rain_days, lag_weights, route, simulate, water_input
from srm.metrics import r_squared, volume_difference

ONE = np.array([100.0])


def test_one_day_by_hand():
    # melt 0.5*10*0.4 = 2 cm, runoff 0.6*2 + 0.5*1 = 1.7 cm over 100 km2 = 19.676 m3/s
    inflow, _ = water_input([[10.0]], [[0.4]], [[1.0]], ONE, 0.5, 0.6, 0.5)
    assert inflow[0] == pytest.approx(1.7 * 100 * 10000 / 86400)
    q = route([inflow[0], 0.0], 50.0, 1.0, 0.1)
    k = 50.0 ** -0.1
    assert q[1] == pytest.approx(inflow[0] * (1 - k) + 50.0 * k)


def test_lag_weights():
    assert lag_weights(18) == (0, 1, 0)
    assert lag_weights(24) == (0, 0.75, 0.25)
    for h in range(0, 43):
        assert sum(lag_weights(h)) == pytest.approx(1) and min(lag_weights(h)) >= 0


def test_rain_contributing_area():
    kw = dict(area=ONE, a=0.0, cs=0.0, cr=1.0)
    bare, _ = water_input([[5.0]], [[0.75]], [[2.0]], rca=0, **kw)
    whole, _ = water_input([[5.0]], [[0.75]], [[2.0]], rca=1, **kw)
    assert bare[0] == pytest.approx(whole[0] * 0.25)


def test_no_melt_below_freezing_and_new_snow_is_conserved():
    T = np.array([[-5.0], [-5.0], [10.0], [10.0]])
    P = np.array([[1.0], [1.0], [0.0], [0.0]])
    inflow, _ = water_input(T, np.zeros((4, 1)), P, ONE, 0.15, 1.0, 1.0, t_crit=0.0)
    assert inflow[0] == inflow[1] == 0
    assert inflow.sum() == pytest.approx(2.0 * 100 * 10000 / 86400)


def test_heavy_rain_lasts_five_days_and_speeds_recession():
    hot = heavy_rain_days([0, 7, 0, 0, 0, 0, 0, 0], 6.0)
    assert hot.tolist() == [False] + [True] * 5 + [False] * 2
    dry = np.zeros(8)
    assert route(dry, 100.0, 1.0, 0.05, heavy=hot)[-1] < route(dry, 100.0, 1.0, 0.05)[-1]


def test_zone_temperature_falls_with_height():
    assert (np.diff(zone_temperature([15.0])[0]) < 0).all()


def test_metrics():
    obs = np.array([1.0, 2.0, 3.0])
    assert r_squared(obs, obs) == 1
    assert volume_difference(obs, obs * 0.9) == pytest.approx(10)


def test_seasons():
    assert season_index([12, 1, 2, 3, 6, 9, 11]).tolist() == [0, 0, 0, 1, 2, 3, 3]


def test_demo_recovers_its_own_flow_across_years():
    table = demo_table(days=900)
    data = arrays(table)
    assert data["T"].shape == (900, N_ZONES)
    model = YearModel(data, ZONE_AREA_KM2, DEMO_X, DEMO_Y)
    assert r_squared(data["Q"], model.run(DEMO_PARAMETERS)) > 0.9
