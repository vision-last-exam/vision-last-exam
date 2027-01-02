"""From the task directory, compare scalar angular separations with the full joint bearings."""

from alternatives import S, d, uv, absolute, frame, M, site, np, least_squares
from solve import unit
import json

# Try the same 2-D feature associations as the full fit. Discard relative azimuth.
fixed = frame @ absolute
rs = 6371.0
scale = 32000.0


def quarter(z):
    return np.arctan2(np.linalg.norm(np.cross(z, fixed), axis=-1), (z * fixed).sum(-1))


def distance(x):
    return quarter(unit(M - x[..., None, :]))


def solve():
    n = 80000
    i = np.arange(n)
    z = (i + 0.5) * 2 / n - 1
    a = i * (np.pi * (3 - np.sqrt(5)))
    xy = np.sqrt(1 - z * z)
    test = rs * np.column_stack([xy * np.cos(a), xy * np.sin(a), z])
    test = test[np.min(test @ M.T, axis=1) > rs**2]
    predicted = distance(test)
    out = []
    for j, x in enumerate(S[d < 3], 1):
        observed = np.arctan2(np.linalg.norm(np.cross(uv, x), axis=-1), uv @ x)
        errors = np.linalg.norm(predicted - observed, axis=1)
        seeds = []
        for pos in test[np.argsort(errors)[:500]]:
            if all(np.linalg.norm(pos - p) > 400 for p in seeds):
                seeds.append(pos)
                if len(seeds) == 12:
                    break
        valid = []

        def objective(p):
            return np.r_[(distance(p) - observed) * scale, (np.linalg.norm(p) - rs) / 2]

        for p in seeds:
            fit = least_squares(objective, p, x_scale="jac")
            if np.min((M - fit.x) @ fit.x) <= 0 or np.linalg.norm(fit.fun) > 0.01:
                continue
            if all(np.linalg.norm(fit.x - a) > 2.0 for a in valid):
                valid.append(fit.x)
        for point in valid:
            out.append(
                dict(
                    match=j,
                    position_km=point.round(2).tolist(),
                    station_error_km=round(float(np.linalg.norm(point - site)), 2),
                    separation_residual_px=float(np.linalg.norm(objective(point)[:2])),
                )
            )
    return out


if __name__ == "__main__":
    print(json.dumps(solve(), indent=2))
