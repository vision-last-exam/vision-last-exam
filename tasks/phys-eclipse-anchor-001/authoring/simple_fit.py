"""Test whether coarse image registration supports geolocation without explicit distortion fitting."""

from controls import info, site, pictures, prepare_images
from solve import np, first, sky, chartfit


def fit(n, t):
    (a, b), m = prepare_images(info, pictures, n, 60)
    offset, z, d, indices = first(b, a)
    # Moving the lunar position by the same 2D similarity aligns the two camera images.
    h = (complex(*m[0]) - offset) / z
    matches = d < t
    rays = sky(np.array([[h.real, h.imag], m[1]]), 32000, 0.0)
    data = dict(stars=sky(b[matches], 32000, 0.0), images=info["images"])
    pairs = [
        (v, np.array(f["moon"]) @ np.array(f["from_inertial"]).T)
        for v, f in zip(rays, info["images"])
    ]
    ranked = chartfit(data, pairs, np.array(info["anchor"]))
    if not ranked:
        return int(matches.sum()), None
    return int(matches.sum()), round(float(np.linalg.norm(site - ranked[0][2])), 1)


if __name__ == "__main__":
    for n in [30, 40, 55, 70, 85, 100]:
        for t in (1.5, 3.0, 6.0, 12.0):
            print(
                "detection cap, match limit, matches, km error",
                n,
                t,
                *fit(n, t),
                flush=True,
            )
