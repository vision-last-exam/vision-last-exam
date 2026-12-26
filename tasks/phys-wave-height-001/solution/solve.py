import json
from pathlib import Path
import argparse
from PIL import Image
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import brentq

def sensor_features(tile, cal):
    # Each 16x16 block contains 64 samples per channel. Keep the sensor order
    # so calibration and inference use the same angle sign.
    xx, rr = sampling(cal)
    hom = np.array(cal["world_cm_to_pixel"])
    uvw = np.einsum("ij,j...->i...", hom, np.array([xx, rr, np.ones_like(xx)]))
    u, v = (uvw[:2] / uvw[2] - 7.5) / 16.
    assert u.min() >= 0 and u.max() < 152 and v.min() >= 0 and v.max() < 127
    p, q, r, s = [map_coordinates(tile[:, :, k], (v, u), order=1) for k in range(4)]
    # Average the signed double angle over 10 longitudinal and 20 transverse positions.
    return np.arctan2(q-r, s-p).reshape(20, 7, 10).mean(axis=(0, 2))


def sampling(cal):
    x = np.array(cal["gauge_x_cm"])
    xx = x[:-1, None] + np.diff(x)[:, None] * (np.arange(10)+0.5) / 10
    return np.meshgrid(xx.ravel(), np.array(cal["strip_r_cm"]))


def angle_response(cal):
    # Estimate the camera pose from the still-water homography and approximate intrinsics.
    # For a unidirectional wave, the surface normal is proportional to (-slope, 0, 1).
    f = cal["lens_mm"] * 1000 / cal["pixel_pitch_um"]
    K = np.array([[f, 0., cal["principal_point_px"][0]], [0., f, cal["principal_point_px"][1]], [0., 0., 1.]])
    E = np.linalg.inv(K) @ np.array(cal["world_cm_to_pixel"])
    scale = (np.linalg.norm(E[:, 0]) + np.linalg.norm(E[:, 1])) / 2
    left, _, right = np.linalg.svd(E[:, :2], full_matrices=False)
    axes = left @ right
    R = np.column_stack([axes, -np.cross(axes[:, 0], axes[:, 1])])
    C = -R.T @ E[:, 2] / scale
    xx, rr = sampling(cal)

    def angle(slope):
        # Project the cross product of the normal and view direction using the sensor sign.
        ex = rr - C[1]
        ey = C[0] - xx + slope*C[2]
        ez = ex*slope
        x = R[0, 0]*ex + R[0, 1]*ey + R[0, 2]*ez
        y = R[1, 0]*ex + R[1, 1]*ey + R[1, 2]*ez
        return -2*np.arctan(y/x).reshape(20, 7, 10).mean(axis=(0, 2))

    return angle


def estimate(features, cal):
    # Invert the modeled change from a flat surface for each interval.
    # The measured reference accounts for the static angle offset of each gauge interval.
    angle = angle_response(cal)
    flat = angle(0.0)
    change = features - np.asarray(cal["reference_rad"])
    slope = np.empty_like(change)
    for i, j in np.ndindex(change.shape):
        def residual(s):
            return angle(s)[j] - flat[j] - change[i, j]

        # Bracket the small-slope branch around a horizontal surface.
        slope[i, j] = brentq(residual, -0.2, 0.2)
    delta_mm = slope * np.diff(cal["gauge_x_cm"]) * 10
    return np.c_[np.zeros(len(features)), np.cumsum(delta_mm, axis=1)]



def pool(raw):
    if raw.shape != (2048,2448) or raw.dtype != np.uint8:
        raise ValueError("Expected an 8-bit 2448 x 2048 mosaic")
    parts = raw.reshape(128,8,2,153,8,2).mean(axis=(1,4),dtype=np.float32)
    return parts.transpose(0,2,1,3).reshape(128,153,4)


def solve(assets):
    cal = json.loads((assets/"calibration.json").read_text(encoding="utf8"))
    features = []
    for i in range(6):
        with Image.open(assets/"frames"/f"frame_{i:02}.tiff") as im:
            features.append(sensor_features(pool(np.asarray(im)), cal))
    heights = estimate(np.asarray(features), cal)
    spans = np.ptp(heights,axis=1)
    i = int(spans.argmax())
    return dict(frame=i, highest_point=int(heights[i].argmax()+1),
                lowest_point=int(heights[i].argmin()+1),
                height_difference_mm=round(float(spans[i]),4))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("workspace",type=Path,nargs="?",default=Path("/workspace"))
    args=parser.parse_args()
    result=solve(args.workspace)
    (args.workspace/"answer.json").write_text(json.dumps(result,indent=2)+chr(10),encoding="utf8")
    print(result)
