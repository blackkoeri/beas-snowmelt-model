"""Elevation zones of the upper Beas basin above Pandoh Dam (from the DEM)."""
import numpy as np

ZONE_RANGE_M = ["840-1400", "1400-2100", "2100-2700", "2700-3300", "3300-3900",
                "3900-4500", "4500-5100", "5100-5700", "5700-6550"]
ZONE_AREA_KM2 = np.array([192.12, 702.11, 830.81, 801.52, 649.08,
                          774.43, 792.50, 347.34, 18.30])
ZONE_MEAN_ELEV_M = np.array([1207.87, 1782.60, 2408.90, 2988.51, 3597.41,
                             4213.33, 4792.00, 5294.64, 5878.78])
BASE_STATION_M = 1262.0
N_ZONES = len(ZONE_AREA_KM2)


def zone_temperature(base_temp, lapse_rate=0.60):
    """Move base-station temperature (deg C) to each zone. lapse_rate is deg C per 100 m."""
    shift = lapse_rate * (BASE_STATION_M - ZONE_MEAN_ELEV_M) / 100.0
    return np.asarray(base_temp, float)[:, None] + shift
