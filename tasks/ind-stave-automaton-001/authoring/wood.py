"""Optical stained section and raking-light negative of brushed end bevels."""
import numpy as np
import cv2
from PIL import Image
from record import STEP, RESOLUTION

cv2.setNumThreads(1)


def cut(sheet, x, y):
    x = np.asarray(x) * RESOLUTION
    left = x.astype(int)
    f = x - left
    co = (sheet[left] + (sheet[left+1] - sheet[left]) * f[..., None, None])
    q = np.asarray(y)[..., None] - 9.
    return co[..., 0] + q * (co[..., 1] + co[..., 2] * q), co[..., 3]


def rough(rng, shape, sx, sy):
    a = rng.normal(size=shape).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), sx, sigmaY=sy)
    return a / a.std()


def tissue(rng, z, w, rate):
    # Axial surface at fixed depth, z is the downward radial coordinate here.
    h, cols = int(54*rate), len(z)
    sh = h, cols
    zm = (np.arange(h)[:, None]+.5) / rate
    chips = .020 * rough(rng, sh, .075*rate, .14*rate)
    density = np.zeros(sh)
    for k in range(z.shape[1]):
        dist = (zm - z[:, k] - chips) / w[:, k]
        density += np.exp(-.5 * dist**2)
    # Stained transverse wood, unequal reflectance of earlywood and latewood.
    tissue = (rough(rng, sh, .12*rate, .5*rate)*3.6
              + rough(rng, sh, .24*rate, .035*rate)*7.6
              + rough(rng, sh, .06*rate, .055*rate)*9.
              + rough(rng, sh, .8*rate, .85*rate)*3.9)
    # Fine radial rays cross the latewood as long pale lines.
    for origin in rng.uniform(0, cols, 7):
        u = np.arange(cols)[None, :] - origin - (zm-27)*rng.uniform(-.09,.09)*rate
        tissue += np.exp(-u**2/(2*(.062*rate)**2)) * rng.uniform(-18.,25.)
    # Irregular dark resin flecks and pores.
    for c, d in zip(rng.uniform(0, cols, 55), rng.uniform(0, h, 55)):
        cv2.circle(tissue, (int(c), int(d)), rng.integers(1, 4).item(),
                   rng.uniform(-70., -18.), -1)
    rgb = (np.array([212, 155, 96]) + tissue[..., None]
           - density[..., None] * [89, 92, 68])
    return np.clip(rgb, 0, 255).astype('uint8')


def transverse(rng, sheet, i, mirrored):
    # Across a flat, 8 mm wide exposed witness at x = 0
    y = 5 + (np.arange(176)+.5)/22
    z, width = cut(sheet, y*0+i*STEP+11.5, y)
    a = tissue(rng, z, width, 22)
    return a[:, ::-1] if mirrored else a


def casts(rng, sheet, i, corner):
    """A replica viewed along the grain. x is distance back into the wood."""
    panels = []
    rate = 22
    shape = 54 * rate, 93
    z = (np.arange(shape[0])[:, None]+.5) / rate
    u = (np.arange(shape[1])[None, :]+.5) / rate
    for side, control in enumerate(corner):
        h = np.interp(z, np.arange(len(control)) * .25, control)
        x = (11. + u - h if side == 0 else h - u) + i*STEP
        y = u if side == 0 else 18.-u
        # Sample growth contours as the plane sweeps in x. The narrow mask
        # excludes material beyond the true corner of this piece.
        x = np.clip(x, i*STEP, i*STEP+11.)
        zm = z - .013 * rough(rng, shape, .074*rate, .12*rate)
        density = np.zeros(shape)
        for k in range(10):
            # Points more than 8 mm from the center cannot carry this band.
            r = slice(max(0, round((6+4.667*k-8)*rate)),
                      min(shape[0], round((6+4.667*k+8)*rate)))
            p, w = cut(sheet[:, k:k+1], x[r], y)
            dist = (zm[r] - p[..., 0]) / w[..., 0]
            density[r] += np.exp(-.5 * dist**2)
        # Hard latewood protrudes in brushed wood, recesses in the cast.
        # Height toward the camera of this negative, on its own mount.
        height = (h - u - .43 * density
                  + .009 * rough(rng, shape, .10*rate, .13*rate)
                  + .0018 * rough(rng, shape, 1., 1.))
        dz, du = np.gradient(height * rate)
        normal = (1+dz**2 + du**2)**-.5
        # A large overhead diffuser and high raking key.
        lambert = np.maximum(0, (.90*dz - .29*du + .32)*normal)
        gloss = np.maximum(0, (.65*dz - .69*du + .317)*normal)**24
        a = np.clip(59 + 145*lambert + 44*gloss + 2.*rough(rng, shape, 3, 1),
                    50, 250)
        panels.append(np.where(u < h, a, 18).astype('uint8'))
    return panels


def negatives(folder, rng, sheet, inspection, corners):
    # Each slide 8 pairs. Framing in the microscope stage is common to all.
    for page in range(len(inspection)//8):
        canvas = np.full((1248, 1920), 36, 'uint8')
        for j, i in enumerate(inspection[page*8:page*8+8]):
            for side, panel in enumerate(casts(rng, sheet, i, corners[i])):
                u = j*240 + [20, 127][side]
                canvas[27:1221, u-3:u+96] = 87
                canvas[30:1218, u:u+93] = panel
        Image.fromarray(canvas).save(folder / f"relief-{page+1:02d}.jpg",
                                     quality=86, optimize=True)


def slides(folder, rng, sheet, rec):
    for pg in range(12):
        canvas = np.full((1248, 3200, 3), [37, 49, 55], 'uint8')
        for n in range(16):
            j = pg*16+n
            if j == len(rec["witnesses"]):
                break
            u = 200*n+12
            img = transverse(rng, sheet, rec["witnesses"][j], rec["reversed"][j])
            canvas[26:1222, u-4:u+180] = [129, 122, 107]
            canvas[30:1218, u:u+176] = img
        Image.fromarray(canvas).save(folder / f"slips-{pg+1:02d}.jpg",
                                     quality=81, optimize=True)
