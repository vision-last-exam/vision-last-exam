"""Find compact attenuation excess with no comparable continuing vessel arms."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PITCH = np.array([1.25, .626953, .626953])  # z,y,x in mm


def lung_mask(a):
    out = np.zeros_like(a, bool)
    for k, image in enumerate(a):
        ids, _ = ndi.label(image < -400)
        counts = np.bincount(ids.ravel())
        counts[np.unique(np.r_[0, ids[0], ids[-1]])] = 0
        air = counts[ids] > 5000
        expanded = ndi.distance_transform_edt(~air) <= 10
        out[k] = ndi.binary_fill_holes(ndi.distance_transform_edt(expanded) > 10)
    return out


def directions(n=256):
    # Approximately uniform directions on a hemisphere. Sample both signs below.
    i = np.arange(n) + .5
    h = i / n
    r = np.sqrt(1 - h*h)
    phi = np.pi * (3 - np.sqrt(5)) * i
    return np.column_stack([h, r*np.cos(phi), r*np.sin(phi)])


def radial_profile(volume, center):
    # Probe possible vessel axes in physical space. Thin vessels may bend,
    # so allow up to 30 degrees of deflection across the center.
    dirs = directions()
    d = np.vstack((dirs, -dirs))
    coords = center + np.arange(1, 8)[:, None, None] * d[None, :, :] / PITCH
    hu = ndi.map_coordinates(volume, coords.transpose(2, 0, 1), order=1, cval=0)
    core = np.median(hu[:2])
    arms = hu[3:].mean(axis=0)
    order = np.argsort(-arms)
    through = max(min(arms[i], arms[d @ d[i] < -.866].max()) for i in order[:16])
    return float(core), float(through)


def candidates(volume):
    # The near-horizontal streaks have high spatial frequency across rows.
    # Average more across rows than columns, retaining native z resolution.
    # The unsmoothed input is still used for the lung envelope.
    mask = lung_mask(volume)
    depth = ndi.distance_transform_edt(mask, sampling=PITCH)
    filtered = ndi.gaussian_filter(volume, (0, 1.35, .75))
    components, _ = ndi.label(mask & (filtered > -350))
    for i, box in enumerate(ndi.find_objects(components), 1):
        sizes = np.array([s.stop - s.start for s in box]) * PITCH
        # Allow a margin around the stated diameter for partial volume.
        if not 4 <= sizes.max() <= 11 or sizes.min() < 1.2 or sizes[0] < 2.5:
            continue
        if box[0].start == 0 or box[0].stop == len(volume):
            continue
        pts = np.argwhere(components[box] == i) + [s.start for s in box]
        if len(pts) < 15:
            continue
        center = pts.mean(0)
        # Exclude chest-wall edges. The projection shows the focus is internal.
        if depth[tuple(np.rint(center).astype(int))] < 3:
            continue
        core, through = radial_profile(filtered, center)
        # Weight by transverse spread on the second principal axis. An isolated
        # mass is thick in all directions and has weaker continuation than core.
        inertia = np.linalg.eigvalsh(np.cov((pts * PITCH).T))
        score = max(core - through, 0) * np.sqrt(max(0, inertia[1]))
        yield score, center, core, through


def solve(folder):
    volume = np.stack([np.asarray(Image.open(p), dtype=np.float32) - 32768
                       for p in sorted(folder.glob("z_*.png"))])
    best = max(candidates(volume), key=lambda item: item[0])
    return {"nodule_xyz": np.rint(best[1][::-1]).astype(int).tolist()}


if __name__ == "__main__":
    workspace = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    (workspace / "answer.json").write_text(json.dumps(solve(workspace / "assets")) + "\n",
                                           encoding="utf-8")
