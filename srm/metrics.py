"""The two accuracy measures WinSRM reports."""
import numpy as np


def r_squared(observed, simulated):
    """1 - residual sum of squares / total sum of squares (same form as Nash-Sutcliffe)."""
    observed, simulated = np.asarray(observed, float), np.asarray(simulated, float)
    return 1 - np.sum((observed - simulated) ** 2) / np.sum((observed - observed.mean()) ** 2)


def volume_difference(observed, simulated):
    """Percent by which the simulated volume falls short of the observed volume."""
    return (np.sum(observed) - np.sum(simulated)) / np.sum(observed) * 100
