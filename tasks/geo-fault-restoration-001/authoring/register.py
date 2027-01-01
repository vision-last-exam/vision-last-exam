"""Independent transfer of the published profile intersections into the task grid.
Arguments are the original USGS tif and Lk35b_PrfLoc.jpg. No solution imports.
"""
import hashlib
import sys
import numpy as np
from PIL import Image
import rasterio
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize


def rotation(degrees):
    a = np.radians(degrees)
    return np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])


def locate(tif, jpg):
    with open(jpg, 'rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == (
            '8e895f1e879810910fccf92fb7b76c5ceca46056053cc4448f5ac56a9e213916')
    chart = Image.open(jpg).convert('RGB')
    # Fixed scale from 20 m tick spacing. Grid convergence changes across UTM zones.
    matrix = rotation(-3.51)/4.845
    y, x = np.mgrid[78:790:4, 165:1070:4]
    u, v = (matrix @ np.array([x.ravel()-155, y.ravel()-68]))
    reference = gaussian_filter(np.asarray(chart.convert('L'), dtype=float), 4)[y,x].ravel()
    with rasterio.open(tif) as src:
        z = src.read(1, window=rasterio.windows.Window(6650, 4050, 400, 400))

    def fit(scale):
        dy, dx = np.gradient(gaussian_filter(z, scale))

        def loss(params):
            i, j, az = params
            light = (dy*np.cos(az)+dx*np.sin(az)+.25)/np.sqrt(1+dx*dx+dy*dy)
            sampled = map_coordinates(light, [v+j,u+i], order=1)
            return -np.corrcoef(sampled, reference)[0,1]

        opt = minimize(loss, [100,136,.4], method='Powell')
        print('scale, correlation, translation', scale, -opt.fun, opt.x[:2]+1450)
        return opt.x[:2]+1450

    r,g,b = np.asarray(chart).transpose(2,0,1)
    yellow = (r>160) & (g>160) & (b<120)
    left = np.indices(r.shape)[1] < 700

    def line(mask):
        y,x = np.where(mask)
        return np.polyfit(x,y,1)

    def intersection(profile, side):
        first = line(profile)
        a,b = first - line(yellow & side)
        return np.array([-b/a, np.polyval(first,-b/a)])

    points = [intersection((b>150)&(g<100)&(r<100), left),
              intersection((r>150)&(b<100)&(g<100), ~left)]
    print('published intersections', points)
    for scale in [.5, 1, 1.5, 2]:
        origin = fit(scale)
        for name,p in zip('UD',points):
            local = origin + matrix @ (p - [155,68])
            utm = [745194.5,3957405.5] + local*np.array([1,-1])
            pixel = [1143,1169] + rotation(186.6) @ (local-[1625.4,1639.1])
            print(name, 'UTM10N', utm, 'output', pixel)


if __name__ == '__main__':
    locate(*sys.argv[1:])
