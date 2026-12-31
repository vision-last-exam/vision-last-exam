"""Estimate the camera path from the public video and gate survey, starting from scratch."""
import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import pycolmap as pc
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from resolve import initial_map, rolling_projector, rays


def views(video, root):
    images = root / "images"
    images.mkdir()
    frames = cv2.VideoCapture(str(video))
    if not frames.isOpened():
        raise ValueError("Cannot open video")
    names, descriptors = [], []
    fps = frames.get(cv2.CAP_PROP_FPS)
    # Use a 20 Hz map for geometry only. Motion estimation revisits all frames.
    first = round(1.5*fps)
    stop = int(frames.get(cv2.CAP_PROP_FRAME_COUNT)) - round(2.1*fps)
    for f in range(stop):
        ok, image = frames.read()
        if not ok:
            raise ValueError("Truncated stream")
        # Omit the static ends. Keep both approaches and exits.
        if f < first or f % 6:
            continue
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        name = f"{f:05d}.png"
        (images / name).write_bytes(cv2.imencode(".png", gray, [16, 1])[1].tobytes())
        small = cv2.resize(gray, (24, 18), interpolation=cv2.INTER_AREA)
        v = small.ravel().astype(np.float32)
        v -= v.mean()
        names.append(name)
        descriptors.append(v / (np.linalg.norm(v) + 1e-5))
    frames.release()

    # Join nearby views and propose loop closures from distant revisits.
    x = np.stack(descriptors)
    similarity = x @ x.T
    pairs = set()
    for k in range(len(names)):
        for lead in (1, 2, 3, 5, 8):
            if k + lead < len(names):
                pairs.add((k, k + lead))
        scores = similarity[k].copy()
        scores[max(0, k-54):k+55] = -2
        for rank in range(7):
            j = int(np.argmax(scores))
            if scores[j] < .54:
                break
            for other in ([j, j-2, j+2] if rank < 2 else [j]):
                if 0 <= other < len(names):
                    pairs.add((min(k, other), max(k, other)))
            scores[max(0, j-56):j+57] = -2
    path = root / "pairs.txt"
    path.write_text("".join(f"{names[k]} {names[j]}\n" for k, j in sorted(pairs)))
    return images, path


def build(workspace, root):
    cv2.setNumThreads(1)
    pc.set_random_seed(7)
    course = json.loads((workspace / "course.json").read_bytes())
    lens = course["camera"]["fisheye_approx"]
    values = [lens[k] for k in ("fx", "fy", "cx", "cy", "k1", "k2", "k3", "k4")]
    images, pairs = views(workspace / "race.mp4", root)
    db = root / "map.db"
    camera = pc.ImageReaderOptions(camera_model="OPENCV_FISHEYE",
                                   camera_params=",".join(map(str, values)))
    ext = pc.FeatureExtractionOptions(num_threads=3)
    # Detect at native resolution. Avoid upsampling every frame just to
    # locate the coarse map used to rectify the racing gates.
    ext.sift.first_octave = 0
    ext.sift.peak_threshold = .004
    ext.sift.max_num_features = 640
    pc.extract_features(db, images, camera_mode=pc.CameraMode.SINGLE,
                        reader_options=camera, extraction_options=ext, device=pc.Device.cpu)
    match = pc.FeatureMatchingOptions(num_threads=3)
    match.sift.max_ratio = .82
    pc.match_image_pairs(
        db, matching_options=match, device=pc.Device.cpu,
        pairing_options=pc.ImportedPairingOptions(match_list_path=pairs, block_size=600),
        verification_options=pc.TwoViewGeometryOptions(min_num_inliers=12),
    )
    # Refine small neighbourhoods as new views arrive. Delay expensive
    # global passes until either the camera set or the point cloud has grown.
    opts = pc.IncrementalPipelineOptions(
        num_threads=3, random_seed=7, min_num_matches=14, min_model_size=12,
        max_num_models=4, ba_global_max_num_iterations=14, ba_local_max_num_iterations=8,
        ba_global_max_refinements=1, ba_local_max_refinements=1,
        ba_global_frames_ratio=1.55, ba_global_points_ratio=1.65,
        ba_global_function_tolerance=1e-5, ba_local_function_tolerance=1e-4,
        ba_refine_focal_length=False, ba_refine_extra_params=False, extract_colors=False,
    )
    opts.mapper.init_min_num_inliers = 45
    opts.mapper.abs_pose_min_num_inliers = 15
    opts.mapper.abs_pose_max_error = 7.
    opts.mapper.init_min_tri_angle = 5.
    opts.mapper.max_reg_trials = 5
    output = root / "models"
    output.mkdir()
    models = pc.incremental_mapping(db, images, output, options=opts)
    model = max(models.values(), key=lambda m: len(m.images))
    readout = course["camera"]["readout_frames"]
    # A free reconstruction suggests image regions in which to look for a gate.
    # Make all survey observations from this run's video frames.
    local = pc.Reconstruction(model)
    correct_readout(local, readout, None)
    refs = find_rims(local, course, images)
    del local
    config = tie_course(model, course, refs)
    correct_readout(model, readout, config)
    return model


# Rectify each candidate opening into a small patch in its own plane.
# A half-width of the nominal opening spans 20 samples.
N = 72


def plane(rim):
    center = rim.mean(0)
    x = (rim[1]+rim[2]-rim[0]-rim[3])*.25
    y = (rim[2]+rim[3]-rim[0]-rim[1])*.25

    def points(u, v):
        return center+(u/20)[..., None]*x+(v/20)[..., None]*y

    return center, points


def rectify(img, project, k, points):
    grid = np.arange(-N, N+1, 4)
    x, y = np.meshgrid(grid, grid)
    uv = project(k, points(x, y))
    # Interpolate the inverse projection before sampling the frame.
    s = np.arange(-N, N+1)
    xy = CubicSpline(grid, CubicSpline(grid, uv)(s), axis=1)(s)
    return cv2.remap(img, xy.astype(np.float32)-.5, None, cv2.INTER_LINEAR, borderValue=200)


def peak(img):
    """Look for four dark strips immediately outside a brighter opening."""
    img = img.astype(np.float32)
    h = np.arange(-30, 31)+N
    hi = -np.inf
    for d in range(13, 31, 2):
        span, thick = round(d*.66), max(1, round(d*.09))
        bh = cv2.blur(img, (2*span+1, 2*thick+1))
        bv = cv2.blur(img, (2*thick+1, 2*span+1))
        dist = round(.125*d)
        total = np.zeros((len(h), len(h)), np.float32)
        weakest = 100
        for sign in [-1, 1]:
            outer = h+sign*(d+dist)
            inner = h+sign*(d-dist)
            for dark, light in ((bh[outer[:, None], h], bh[inner[:, None], h]),
                                (bv[h[:, None], outer], bv[h[:, None], inner])):
                edge = np.clip(light-dark, -35, 55)+.4*np.clip(90-dark, -50, 50)
                total += edge
                weakest = np.minimum(weakest, edge)
        score = total*.25+.32*weakest-.06*np.hypot((h-N)[:, None], h-N)-.45*abs(d-20)
        i, j = np.unravel_index(score.argmax(), score.shape)
        if score[i, j] > hi:
            hi = float(score[i, j])
            proposal = np.array([h[j], h[i], d])
    return hi, proposal


def refine_square(rect, proposal):
    """Fit four lines to signed gradients and intersect them to get the corners."""
    center, d = proposal[:2], proposal[2]
    normals = np.array([[0, -1], [1, 0], [0, 1], [-1, 0]])
    tangent = np.roll(normals, -1, axis=0)
    t = np.linspace(-.76, .76, 19)*d
    z = np.arange(-round(.42*d), round(.42*d)+.01, .5)
    uv = (center+normals[:, None, None, :]*(d+z[:, None])
          + tangent[:, None, None, :]*t[:, None, None])
    img = cv2.GaussianBlur(rect.astype("f"), (3, 3), .7)
    q = cv2.remap(img, uv.astype("f").reshape(-1, len(z), 2), None,
                  cv2.INTER_LINEAR, borderValue=200).reshape(4, len(t), -1)
    gradient = q[:, :, :-4]-q[:, :, 4:]
    axis = z[2:-2]
    fit = np.zeros((4, 2))
    for scale in [.19, .12, .075, .06]:
        dz = axis-(fit[:, 0, None, None]+fit[:, 1, None, None]*t[None, :, None])
        strength = np.maximum(0, gradient-3)*np.exp(-.5*(dz/(scale*d))**2)
        wt = strength**2
        mass = wt.sum(-1)
        pos = (wt@axis)/(mass+1e-6)
        m = np.minimum(mass, 3000)
        a = np.column_stack([np.ones(len(t)), t])
        h = a.T@(m[:, :, None]*a)
        b = a.T@(m*pos)[:, :, None]
        fit = np.linalg.solve(h+np.diag([.1, 150]), b)[:, :, 0]
    normal = normals-fit[:, 1, None]*tangent
    offsets = d+fit[:, 0]
    mat = np.stack([np.roll(normal, 1, axis=0), normal], axis=1)
    if np.min(abs(np.linalg.det(mat))) < .3:
        return None
    edges = np.sqrt(np.minimum(mass, 3600)).mean(1)
    if edges.min() < 7 or edges.mean() < 18 or abs(fit[:, 1]).max() > .36:
        return None
    rhs = np.stack([np.roll(offsets, 1), offsets], 1)
    return np.linalg.solve(mat, rhs[:, :, None])[:, :, 0]+center-N


def find_rims(model, course, images):
    views = sorted(model.images.values(), key=lambda im: im.name)
    f = np.array([int(Path(im.name).stem) for im in views])
    x = np.array([im.projection_center() for im in views])
    rotations = np.array([im.cam_from_world().rotation.matrix().T for im in views])
    p, rot = initial_map(x, rotations, course)
    cal = model.cameras[views[0].camera_id].params
    readout = course["camera"]["readout_frames"]
    rims = np.array([g["rim"] for g in course["gates"]])
    gray = [cv2.imdecode(np.frombuffer((images / im.name).read_bytes(), dtype=np.uint8), 0)
            for im in views]
    project = rolling_projector(f, p, rot, cal, readout)
    obs = []
    for j, rim in enumerate(rims):
        center, points = plane(rim)
        vec = center-p
        dist = np.linalg.norm(vec, axis=1)
        cos = np.sum(vec*rot[:, :, 2], axis=1)/dist
        # All surveyed openings face approximately along the course X axis.
        where = np.flatnonzero((abs(vec[:, 0]) > .35*dist) & (abs(vec[:, 0]) > 1.05)
                               & (dist < 10) & (cos > .39))
        q = project(where, np.repeat(center[None, :], len(where), axis=0))
        valid = (q.min(axis=1) > 0) & (q[:, 0] < 640) & (q[:, 1] < 480)
        for k in where[valid]:
            rect = rectify(gray[k], project, k, points)
            score, proposal = peak(rect)
            if score < 30:
                continue
            corners = refine_square(rect, proposal)
            if corners is None:
                continue
            uv = project(k, points(*corners.T))
            if uv.min() >= 3 and uv[:, 0].max() <= 637 and uv[:, 1].max() <= 477:
                obs.append([f[k], j, *uv.ravel()])

    # Reject false windows. A single translation of the surveyed rim
    # must put its four corners close to their observed rolling-shutter rays.
    obs = np.array(obs)
    uv = obs[:, 2:].reshape(-1, 4, 2)
    time = obs[:, :1]+readout*(uv[:, :, 1]/480-.5)
    eye = CubicSpline(f, p)(time)
    rotation = CubicSpline(f, rot)(time)
    ray = rays(uv.reshape(-1, 2)-.5, cal).reshape(len(obs), 4, 3)
    ray = np.einsum("...ij,...j->...i", rotation, ray)
    ray /= np.linalg.norm(ray, axis=2, keepdims=True)
    mat = np.eye(3)-ray[:, :, :, None]*ray[:, :, None, :]
    rim = rims[obs[:, 1].astype(int)]
    b = np.einsum("...ij,...j->...i", mat, eye-rim).sum(1)
    shift = np.linalg.solve(mat.sum(1)+np.eye(3)*1e-9, b[:, :, None])[:, :, 0]
    delta = np.einsum("...ij,...j->...i", mat, rim+shift[:, None]-eye)
    error = np.max(np.linalg.norm(delta, axis=2), axis=1)
    ok = (np.linalg.norm(shift, axis=1) < 1.65) & (error < .145)
    print("Detected rims by gate", np.bincount(obs[ok, 1].astype(int)), flush=True)
    return obs[ok]


def tie_course(model, course, refs):
    """Keep distant map regions in one coordinate system through blurred turns."""
    views = sorted(model.images.values(), key=lambda im: im.name)
    f = np.array([int(Path(im.name).stem) for im in views])
    x = np.array([im.projection_center() for im in views])
    r = np.array([im.cam_from_world().rotation.matrix().T for im in views])
    p, rot = initial_map(x, r, course)
    scale = np.linalg.norm(p - p.mean(0)) / np.linalg.norm(x - x.mean(0))
    basis = rot[0] @ r[0].T
    shift = p.mean(0) - scale*basis @ x.mean(0)
    by_id = dict(zip(f, views))
    rims = np.array([q["rim"] for q in course["gates"]])
    points = rims[refs[:, 1].astype(int)]
    observed = refs[:, 2:].reshape(-1, 4, 2)
    ix = np.searchsorted(f, refs[:, 0])[:, None]
    cal = model.cameras[views[0].camera_id].params
    readout = course["camera"]["readout_frames"]

    def residual(z):
        turn = Rotation.from_rotvec(z[1:4]).as_matrix()
        pos = p @ turn.T * np.exp(z[0]) + z[4:]
        project = rolling_projector(f, pos, turn @ rot, cal, readout)
        return (project(ix, points) - observed).ravel()

    z = least_squares(residual, np.zeros(7), loss="soft_l1", f_scale=4).x
    turn = Rotation.from_rotvec(z[1:4]).as_matrix()
    sim = np.column_stack([scale*np.exp(z[0])*turn @ basis, turn @ shift*np.exp(z[0]) + z[4:]])
    model.transform(pc.Sim3d(sim))
    config = pc.BundleAdjustmentConfig()
    for im in views:
        config.add_image(im.image_id)
    for j, rim in enumerate(rims):
        for h, point in enumerate(rim):
            track = []
            for row in refs[refs[:, 1] == j]:
                im = by_id[int(row[0])]
                index = im.num_points2D()
                im.points2D.append(pc.Point2D(row[2+2*h:4+2*h].astype(float)))
                track.append(pc.TrackElement(im.image_id, index))
            if len(track) < 2:
                raise ValueError("Insufficient views of a surveyed rim")
            pid = model.add_point3D(point, pc.Track(track))
            config.add_constant_point(pid)
    return config


def correct_readout(model, readout, config):
    """Use the initial map's feature depths to refer each ray to mid-frame."""
    views = sorted(model.images.values(), key=lambda im: im.name)
    frames = np.array([int(Path(im.name).stem) for im in views])
    observed = []
    for im in views:
        ids = im.get_observation_point2D_idxs()
        observed.append((ids, np.stack([im.point2D(k).xy for k in ids])))

    cam = model.cameras[views[0].camera_id]
    opts = pc.BundleAdjustmentOptions(refine_focal_length=True, refine_principal_point=True,
                                      refine_extra_params=True, print_summary=False)
    if config is None:
        opts.ceres.loss_function_type = pc.LossFunctionType.SOFT_L1
        opts.ceres.loss_function_scale = 1.3
    else:
        opts.ceres.loss_function_type = pc.LossFunctionType.TRIVIAL
    opts.ceres.solver_options.num_threads = 3
    opts.ceres.solver_options.max_num_iterations = 11
    opts.ceres.solver_options.function_tolerance = 1e-6
    for _ in range(2):
        x = np.array([im.projection_center() for im in views])
        r = np.array([im.cam_from_world().rotation.matrix().T for im in views])
        velocity = CubicSpline(frames, x)(frames, 1)
        dr = CubicSpline(frames, r)(frames, 1)
        omega = r.transpose(0, 2, 1) @ dr
        omega = (omega - omega.transpose(0, 2, 1)) * .5
        for i, (im, (ids, uv)) in enumerate(zip(views, observed)):
            # Bundle adjustment can remove observations. Always correct
            # from original, observed coordinates, never from a prior warp.
            keep = np.array([im.point2D(k).has_point3D() for k in ids])
            uv = uv[keep]
            pts = [im.point2D(k) for k, live in zip(ids, keep) if live]
            if not pts:
                continue
            xyz = np.array([model.points3D[p.point3D_id].xyz for p in pts])
            mid = (xyz - x[i]) @ r[i]
            dt = readout * (uv[:, 1] / cam.height - .5)
            line = mid + (mid @ omega[i] - velocity[i] @ r[i]) * dt[:, None]
            delta = cam.img_from_cam(mid) - cam.img_from_cam(line)
            delta[~np.isfinite(delta).all(axis=1)] = 0
            for p, z in zip(pts, uv + delta):
                p.xy = z
        if config is None:
            pc.bundle_adjustment(model, opts)
        else:
            pc.create_default_bundle_adjuster(opts, config, model).solve()


def save(model, path):
    with path.open("w", encoding="ascii", newline="\n") as out:
        cal = model.cameras[next(iter(model.images.values())).camera_id].params
        print("# OPENCV_FISHEYE," + ",".join(f"{b:.12g}" for b in cal), file=out)
        print("frame,cx,cy,cz,qx,qy,qz,qw", file=out)
        for view in sorted(model.images.values(), key=lambda v: v.name):
            center = view.projection_center()
            rot = view.cam_from_world().rotation.matrix().T
            q = Rotation.from_matrix(rot).as_quat()
            values = ",".join(f"{b:.9f}" for b in [*center, *q])
            print(int(Path(view.name).stem), values, sep=",", file=out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    with TemporaryDirectory() as tmp:
        model = build(args.workspace, Path(tmp))
        save(model, args.output)
