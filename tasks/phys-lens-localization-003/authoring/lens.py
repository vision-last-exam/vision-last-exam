"""Audit a two-component deflection map on its native grid."""

from scipy.integrate import quad
from scipy.ndimage import map_coordinates
from render import WCS, DPL, R, ORIGIN, CENTER, fits, np, project


def distance(z):
    return quad(lambda t: (0.3 * (1 + t) ** 3 + 0.7) ** -0.5, 0, z)[0]


class Lens:
    def __init__(self, cache, w):
        self.w = w
        self.mw = WCS(fits.getheader(cache / DPL[0]))
        self.scale = self.mw.wcs.cdelt[1] * 3600
        self.beta = 1 - distance(0.396) / distance(3.2922)
        self.maps = [fits.getdata(cache / n).astype("f") for n in DPL]
        assert all(m.shape == (4000, 4000) for m in self.maps)

    def to_map(self, pts):
        xy = (pts - ORIGIN) @ R + CENTER
        sky = self.w.pixel_to_world(*xy.T)
        return np.column_stack(self.mw.world_to_pixel(sky))

    def ray(self, pts):
        q = self.to_map(pts)
        d = np.column_stack(
            [map_coordinates(m, q.T[::-1], order=1, output=float) for m in self.maps]
        )
        return ((q - 1999.5) * self.scale - self.beta * d) @ R.T

    def jacobian(self, pts):
        return np.stack(
            [(self.ray(pts + d) - self.ray(pts - d)) / (4 * 0.040) for d in 2 * np.eye(2)],
            axis=-1,
        )

    def roots(self, source):
        # Every root of a bilinear vector field must lie in a cell where
        # each component brackets zero. Solve both equations on each such cell.
        from scipy.ndimage import maximum_filter, minimum_filter

        target = source @ R
        fields = []
        mask = np.ones((3999, 3999), bool)
        for axis, (m, t) in enumerate(zip(self.maps, target)):
            coord = (np.arange(4000) - 1999.5) * self.scale
            f = (coord if axis == 0 else coord[:, None]) - m.astype(float) * self.beta - t
            mask &= minimum_filter(f, 2)[1:, 1:] <= 0
            mask &= maximum_filter(f, 2)[1:, 1:] >= 0
            fields.append(f)
        roots = []
        for y, x in zip(*np.where(mask)):

            def coefficients(f):
                a = f[y, x]
                b, c = f[y, x + 1] - a, f[y + 1, x] - a
                return a, b, c, f[y + 1, x + 1] - a - b - c

            (a, b, c, d), (e, h, i, j) = map(coefficients, fields)
            for u in np.roots([b * j - h * d, a * j + b * i - e * d - h * c, a * i - e * c]):
                if np.iscomplex(u) or not 0 <= u.real <= 1:
                    continue
                u = u.real
                v = (
                    -(a + b * u) / (c + d * u)
                    if abs(c + d * u) > abs(i + j * u)
                    else -(e + h * u) / (i + j * u)
                )
                if 0 <= v <= 1:
                    roots.append((x + u, y + v))
        sky = self.mw.pixel_to_world(*np.array(roots).T)
        png = project(np.column_stack(self.w.world_to_pixel(sky)))
        return png[((png >= 0) & (png < 2048)).all(1)]
