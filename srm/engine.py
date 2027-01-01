"""The SRM equation.

    Q[n+1] = sum over zones of (Cs*a*T*S + Cr*P) * A * (10000/86400) * (1 - k) + Q[n]*k
    k      = x * Q[n]^(-y)

T degree-days (deg C.d), S snow-covered fraction, P rain (cm), A area (km2),
a degree-day factor (cm per deg C.d), Cs / Cr runoff coefficients, k recession.

Three behaviours are copied from WinSRM 1.12 and were checked against its reports:

* Lag time. An 18 h lag uses the previous day's input. Other lags blend two days,
  so 24 h uses 75 % of yesterday and 25 % of the day before.
* Rain contributing area. RCA = 0 counts rain on snow-free ground only, RCA = 1 counts
  rain over the whole zone.
* Heavy rain. When basin-average effective rain reaches the rain threshold, k is
  multiplied by 0.9 for five days, starting that day. This rule was inferred from
  WinSRM's output, not taken from its manual.
"""
import numpy as np

CM_KM2_PER_DAY_TO_M3S = 10_000 / 86_400
K_MAX = 0.99


def lag_weights(lag_hours):
    """Weights on (today's, yesterday's, day-before's) water input, for lags of 0 to 42 h."""
    if not 0 <= lag_hours <= 42:
        raise ValueError("lag_hours must be between 0 and 42")
    if lag_hours <= 18:
        w = lag_hours / 24 + 0.25
        return 1 - w, w, 0.0
    w = (lag_hours - 18) / 24
    return 0.0, 1 - w, w


def water_input(T, S, P, area, a, cs, cr, rca=1.0, t_crit=None):
    """Daily water input to the river.

    T, S, P are (days, zones). a, cs, cr, rca are scalars, (days,) or (days, zones).
    Returns (input in m3/s, basin-average effective rain in cm).
    If t_crit is None all precipitation is rain. Otherwise precipitation on days colder
    than t_crit is stored as new snow on snow-free ground and melts later.
    """
    T, S, P = (np.asarray(v, float) for v in (T, S, P))
    a, cs, cr, rca = (_daily(v) for v in (a, cs, cr, rca))
    S = np.clip(S, 0, 1)
    degree_days = np.maximum(T, 0)
    melt = a * degree_days * S
    rain = P
    if t_crit is not None:
        is_rain = T >= t_crit
        rain = np.where(is_rain, P, 0.0)
        melt = melt + _new_snow_melt(np.where(is_rain, 0.0, P * (1 - S)),
                                     np.broadcast_to(a, T.shape) * degree_days)
    rain = np.where(rca >= 0.5, rain, rain * (1 - S))
    depth = cs * melt + cr * rain
    return (depth * area).sum(1) * CM_KM2_PER_DAY_TO_M3S, (rain * area).sum(1) / np.sum(area)


def _daily(v):
    v = np.asarray(v, float)
    return v[:, None] if v.ndim == 1 else v


def _new_snow_melt(snowfall, potential):
    store = np.zeros(snowfall.shape[1])
    out = np.empty_like(snowfall)
    for d in range(len(snowfall)):
        store = store + snowfall[d]
        out[d] = np.minimum(store, potential[d])
        store = store - out[d]
    return out


def heavy_rain_days(effective_rain, threshold=6.0, duration=5):
    """Days on which the faster, heavy-rain recession applies."""
    hot = np.zeros(len(effective_rain), bool)
    for d in np.flatnonzero(np.asarray(effective_rain) >= threshold):
        hot[d:d + duration] = True
    return hot


def route(inflow, q_start, x, y, lag_hours=18, heavy=None):
    """Turn water input into river flow. q_start is the flow on the first day.

    inflow may be (days,) or (days, runs): many parameter sets are routed at once.
    """
    inflow = np.asarray(inflow, float)
    w0, w1, w2 = lag_weights(lag_hours)
    factor = np.ones(len(inflow))
    if heavy is not None:
        factor[np.asarray(heavy, bool)] = 0.9
    q = np.empty_like(inflow)
    q[0] = q_start
    for d in range(1, len(inflow)):
        prev = np.maximum(q[d - 1], 0.01)
        k = np.minimum(x * prev ** (-y) * factor[d], K_MAX)
        water = w0 * inflow[d] + w1 * inflow[d - 1] + w2 * inflow[max(d - 2, 0)]
        q[d] = water * (1 - k) + prev * k
    return q


def simulate(T, S, P, area, q_start, x, y, a, cs, cr, rca=1.0, lag_hours=18,
             rain_threshold=6.0, t_crit=None):
    """Run the whole model. Any number of days works, including several years in one go."""
    inflow, rain = water_input(T, S, P, area, a, cs, cr, rca, t_crit)
    return route(inflow, q_start, x, y, lag_hours, heavy_rain_days(rain, rain_threshold))
