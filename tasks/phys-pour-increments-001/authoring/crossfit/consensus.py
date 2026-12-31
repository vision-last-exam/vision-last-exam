"""Combine three blind estimates without reference labels or per-item tuning."""

from math import isfinite

KEYS = tuple(f"q{i:02d}" for i in range(12))


def consensus(leading, centroid, two_mode):
    """Pool correlated estimates and minimize worst absolute error across families.

    The leading-edge and centroid solvers share the same inverse-square
    acoustic calibration. Average these two visual estimators within that
    family before combining with the independent two-mode acoustic model.
    The midpoint minimizes the maximum absolute distance to the two family
    estimates. This gives the shared acoustic model one vote in total.
    """
    for values in (leading, centroid, two_mode):
        if set(values) != set(KEYS) or not all(
            isfinite(x) and 0 <= x <= 1000 for x in values.values()
        ):
            raise ValueError("Expected all twelve finite estimates in mL")
    result = {}
    for key in KEYS:
        inverse_square = (leading[key] + centroid[key]) / 2
        result[key] = round((inverse_square + two_mode[key]) / 2, 3)
    return result
