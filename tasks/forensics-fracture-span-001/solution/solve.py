import numpy as np, cv2 as cv, itertools, sys, json
from pathlib import Path
from scipy.spatial import cKDTree

TAGS = "ABCDEFGHIJKLMNO"


def face(base, t, k, h, sm):
    z = cv.imread(str(base / f"{t}_{'xyz'[k]}_{h}.png"), cv.IMREAD_UNCHANGED)
    f = (z.astype("float32") - 32768) / 200
    m = (z > 0).astype("float32")

    def g(x):
        return cv.GaussianBlur(x, (0, 0), sm)

    d = g(m)
    u = g(f * m) / np.maximum(d, 0.001)
    y, x = np.where(z > 0)
    cloud = np.roll(np.c_[(x - 239.5) / 2, (y - 239.5) / 2, f[y, x]], k + 1, axis=1)
    dy, dx = np.gradient(u)
    y, x = np.where((np.hypot(dx, dy) < 0.85) & (d > 0.60) & (abs(f - u) < 0.55))
    p = np.roll(np.c_[(x - 239.5) / 2, (y - 239.5) / 2, f[y, x]], k + 1, axis=1)
    v = np.c_[-2 * dx[y, x], -2 * dy[y, x], np.ones(len(x))]
    normal = np.roll(v / np.linalg.norm(v, axis=1)[:, None], k + 1, axis=1) * (
        1 if h == "hi" else -1
    )
    return cloud, np.c_[p, normal]


def model(base, t, sm=1.6, step=1.2):
    c, n = zip(*(face(base, t, k, h, sm) for k in range(3) for h in ("lo", "hi")))

    def vox(ps, size):
        bins = np.rint(ps[:, :3] / size).astype(int) @ np.array([512 * 512, 512, 1])
        return ps[np.unique(bins, return_index=True)[1]]

    return vox(np.vstack(c), 0.5), vox(np.vstack(n), step)


from scipy.spatial.transform import Rotation


def yaw(theta):
    return Rotation.from_rotvec(np.array([0.0, 0.0, theta])).as_matrix()


def rotate(a, R):
    return (a.reshape(-1, 3) @ R.T).reshape(-1, 6)


def vote(a, b, num=6, step=60, nr=0.105, scale=3.0):
    ta = cKDTree(a[:, 3:])
    vals = []
    for j in range(step):
        theta = j * (2 * np.pi / step)
        rot = yaw(theta)
        c = rotate(b, rot)
        ij = ta.sparse_distance_matrix(cKDTree(-c[:, 3:]), nr, output_type="coo_matrix")
        delta = a[ij.row, :3] - c[ij.col, :3]
        key = np.rint(delta / scale).astype("i") @ np.array([512 * 512, 512, 1])
        k, idx, n = np.unique(key, return_index=True, return_counts=True)
        for h in np.argsort(-n)[:2]:
            vals.append((int(n[h]), theta, delta[idx[h]]))
    keep = []
    for z, t, d in sorted(vals, reverse=True, key=lambda x: x[0]):
        if any(
            abs(np.sin(0.5 * (t - v))) < 0.12 and np.linalg.norm(d - p) < 9
            for _, v, p in keep
        ):
            continue
        keep.append((z, t, d))
        if len(keep) == num:
            break
    return keep


def depthsets(base, t):
    out = []
    for i, h in itertools.product("xyz", ["lo", "hi"]):
        z = cv.imread(str(base / f"{t}_{i}_{h}.png"), cv.IMREAD_UNCHANGED)
        d = (z.astype(np.float32) - 32768) / 200
        k = np.ones((7, 7), np.uint8)
        if h == "lo":
            q = cv.erode(cv.dilate(d, k), k)
        else:
            q = cv.erode(cv.dilate(d, k), k)
        out.append(q)
    return out


def inside(a, p, edge=1.0):
    w = np.rint(2 * p + 239.5).astype(int)
    indices = np.flatnonzero(((w >= 0) & (w < 480)).all(1))
    for k in range(3):
        x = w[indices, (k + 1) % 3]
        y = w[indices, (k + 2) % 3]
        u = a[2 * k][y, x]
        v = a[2 * k + 1][y, x]
        z = p[indices, k]
        indices = indices[(z > u + edge) & (z < v - edge) & (u > -120)]
    return len(indices)


def joint(a, b, p, nt=0.22, dt=0.17):
    if len(a) < len(b):
        return joint(b, a, -p, nt, dt)
    d, t = cKDTree(a[:, :3]).query(b[:, :3] + p, distance_upper_bound=1.0)
    f = b[d < 1]
    c = a[t[d < 1]]
    gap = (c[:, 3:] * (c[:, :3] - f[:, :3] - p)).sum(1)
    s = np.linalg.norm(c[:, 3:] + f[:, 3:], axis=1)
    count = ((s < nt) & (abs(gap) < dt)).sum()
    return count / (len(c) + 10) * count / len(b)


def level(v):
    # Map an approximate up direction onto +z without changing handedness.
    z = np.asarray(v) / np.linalg.norm(v)
    x = np.eye(3)[np.argmin(abs(z))]
    y = np.cross(z, x)
    y /= np.linalg.norm(y)
    return np.stack([np.cross(y, z), y, z])


def fine6(A, B, T, R, t, prior=2500):
    t = t.copy()
    for width in [5, 4, 3, 2.4, 2, 1.6, 1.35, 1.2, 1.1, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]:
        C = rotate(B, R)
        d, j = T.query(C[:, :3] + t, distance_upper_bound=width)
        i = np.where(d < width)[0]
        k = j[i]
        keep = (A[k, 3:] * C[i, 3:]).sum(1) < -0.84
        c = A[k[keep]]
        f = C[i[keep]]
        if len(f) < 20:
            break
        n = c[:, 3:] - f[:, 3:]
        n = n / np.linalg.norm(n, axis=1)[:, None]
        jac = np.c_[n, np.cross(f[:, :3], n)]
        e = (n * (c[:, :3] - f[:, :3] - t)).sum(1)
        w = 1.0 / np.sqrt(1 + (e / 0.30) ** 2)
        # Do not tilt a poorly supported pair far from the retained direction.
        rng = np.r_[0.0, 0.0, 0.0, np.cross(R[:, 2], [0, 0, 1.0]) * prior]
        mat = (jac.T * w) @ jac + np.diag(
            [0.8, 0.8, 0.8, prior + 200, prior + 200, 200]
        )
        step = np.linalg.solve(mat, jac.T @ (w * e) + rng)
        R = Rotation.from_rotvec(step[3:]).as_matrix() @ R
        t += step[:3]
    return R, t


def extract(base, directions, spacing):
    V = {k: level(v) for k, v in directions.items()}
    models = [
        {i: rotate(model(base, i, s, h)[1], V[i]) for i in TAGS}
        for s, h in ((1.2, spacing), (1.25, 0.85), (1.4, 0.66))
    ]
    D = {i: depthsets(base, i) for i in TAGS}
    return V, models, D


def pair(a, b, state, nr=0.125, steps=60, number=6, prior=2500):
    V, (small, big, test), D = state
    if len(small[a]) < len(small[b]):
        a, b = b, a
    cand = vote(small[a], small[b], number, steps, nr, 3.0)
    T = cKDTree(big[a][:, :3])
    out = []
    for count, theta, delta in cand:
        U, t = fine6(big[a], big[b], T, yaw(theta), delta, prior=prior)
        P, Q = test[a], test[b]
        goodness = joint(P, rotate(Q, U), t)
        p = inside(D[a], (Q[:, :3] @ U.T + t) @ V[a])
        q = inside(D[b], ((P[:, :3] - t) @ U) @ V[b])
        out.append(
            (
                float(goodness),
                (p + q) / min(len(P), len(Q)),
                a + b,
                (V[a].T @ U @ V[b]).tolist(),
                (V[a].T @ t).tolist(),
                count,
            )
        )
    return out


def tree(links, pen=40):
    scored = [
        (s * np.exp(-pen * q), tag, np.array(U), np.array(t))
        for s, q, tag, U, t, n in links
    ]
    poses = {k: (np.eye(3), np.zeros(3)) for k in TAGS}
    group = {k: k for k in TAGS}
    used = []
    for score, tag, U, t in sorted(scored, key=lambda v: -v[0]):
        a, b = tag
        k = group[b]
        if k == group[a]:
            continue
        A, x = poses[a]
        B, y = poses[b]
        R = A @ U @ B.T
        d = A @ t + x - R @ y
        for h in TAGS:
            if group[h] == k:
                W, p = poses[h]
                poses[h] = (R @ W, R @ p + d)
                group[h] = group[a]
        used.append((tag, score))
    R, t = poses["M"]
    return {k: (R.T @ W, R.T @ (p - t)) for k, (W, p) in poses.items()}, used


def attach(L, base, pen=40, edge=1.0, cut=0.012):
    coords = {k: model(base, k, 1.4, 1.0)[1][:, :3] for k in TAGS}
    D = {i: depthsets(base, i) for i in TAGS}
    scores = sorted(L, key=lambda x: -x[0] * np.exp(-pen * x[1]))
    # Initially keep one endpoint separate.
    chosen = []
    component = {k: k for k in TAGS}
    extras = []

    def clash(a, b, f):
        U, p = f[a]
        V, q = f[b]
        if np.linalg.norm(p - q) > 200:
            return 0.0
        a1 = inside(D[a], (coords[b] @ V.T + q - p) @ U, edge)
        b1 = inside(D[b], (coords[a] @ U.T + p - q) @ V, edge)
        return (a1 + b1) / min(len(coords[a]), len(coords[b]))

    for item in scores:
        k = item[2]
        if "A" in k:
            extras.append(item)
            continue
        a, b = k
        i, j = component[a], component[b]
        if i == j:
            continue
        pose, _ = tree(chosen + [item], pen)
        bad = max(
            clash(x, y, pose)
            for x in TAGS
            for y in TAGS
            if component[x] == i and component[y] == j
        )
        if bad > cut:
            continue
        chosen.append(item)
        for x in TAGS:
            if component[x] == j:
                component[x] = i
    P, used = tree(chosen, pen)
    mid = {k: np.mean(p, axis=0) for k, p in coords.items()}

    def cent(p, k):
        R, t = p[k]
        return R @ mid[k] + t

    core = [k for k in TAGS if component[k] == component["M"]]
    gap = max(np.linalg.norm(cent(P, x) - cent(P, y)) for x in core for y in core)
    rank = []
    for item in extras:
        s, c, k, R, t, n = item
        if k.replace("A", "") not in core:
            continue
        Q, _ = tree(chosen + [item], pen)
        h = np.linalg.norm(cent(Q, "A") - cent(Q, "M"))
        if h < gap - 5:
            continue
        mx = max(np.linalg.norm(cent(Q, "A") - cent(Q, y)) for y in core)
        if h < mx - 5:
            continue
        bad = max(clash("A", x, Q) for x in core)
        weight = s * np.exp(-pen * (bad + c))
        rank.append((weight, Q["A"][1], k, h, bad))
    return sorted(rank, key=lambda z: -z[0]), used, gap


def unit(a):
    return a / np.maximum(1e-12, np.linalg.norm(a, axis=-1, keepdims=True))


def orient(n):
    z = np.eye(3)[abs(n).argmin(1)]
    x = unit(np.cross(z, n))
    y = np.cross(n, x)
    return np.stack([x, y, n], 1)


def charts(m, step=1.6, radius=6.0):
    c, P = m
    t = cKDTree(c)
    base = orient(P[:, 3:])
    phi = np.arange(20) * np.pi / 10
    uv = (
        radius
        * np.arange(1, 5)[:, None, None]
        / 4
        * np.stack([np.cos(phi), np.sin(phi)], 1)
    )
    data = []
    for j in range(0, len(P), 650):
        xyz = P[j : j + 650, None, :3]
        M = base[j : j + 650]
        v = xyz + uv.reshape(1, -1, 2) @ M[:, :2]
        h, i = t.query(v, k=3)
        rel = c[i].mean(2) - v
        z = np.sum(rel * M[:, None, 2, :], axis=2).reshape(len(v), 4, -1)
        data.append(z)
    a = np.concatenate(data)
    c = np.fft.rfft(a, axis=2) / 10
    # local frame from the first harmonic of the offset surface
    t = -np.angle((c[:, :, 1] * [1.0, 1.0, 1.0, 1.0]).sum(1))
    return P, base, c, t


def normalize(desc, invert=False):
    P, B, c, t = desc
    if invert:
        c = -c.conj()
        t = np.pi - t
        B = B * np.array([1, -1, -1])[None, :, None]
    X = c[:, :, :7] * np.exp(1j * t[:, None, None] * np.arange(7))
    # radial mismatch is informative on a rough fracture
    X = X * np.array([0.55, 0.6, 1.0, 1.0, 1.0, 1.0, 1.0])
    f = np.concatenate([X.real, X.imag], 1).reshape(len(t), -1)
    M = Rotation.from_rotvec(np.c_[0 * t, 0 * t, -t]).as_matrix() @ B
    keep = np.linalg.norm(f, axis=1) > 0.20
    f = f[keep]
    f = f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 0.65) ** 0.60
    return P[keep, :3], M[keep], f.astype("f")


def pairs(u, v, n=3):
    a, A, f = normalize(u)
    b, B, g = normalize(v, True)
    # Use an approximate search from the smaller piece to the larger one.
    i = cKDTree(g).query(f, k=n, eps=0.8)[1].ravel()
    j = np.arange(len(a)).repeat(n)
    R = A[j].transpose(0, 2, 1) @ B[i]
    t = a[j] - np.einsum("nij,nj->ni", R, b[i])
    return R, t, j, i


def propose(R, t, step=8.0, ang=0.23):
    vec = np.c_[t / step, R.reshape(-1, 9) / (1.414 * ang)]
    tree = cKDTree(vec)
    count = tree.query_ball_point(vec, 1, return_length=True)
    poses = []
    for i in np.argsort(-count)[:100]:
        if any(np.linalg.norm(vec[i] - vec[j]) < 0.8 for j in poses):
            continue
        poses.append(i)
        if len(poses) >= 12:
            break
    return [(int(count[i]), R[i], t[i]) for i in poses]


def world(a, b, cs, F, D, count=5):
    if len(cs[a][0]) > len(cs[b][0]):
        a, b = b, a
    R, v, i, j = pairs(cs[a], cs[b])
    proposals = propose(R, v)
    big, test = F
    T = cKDTree(big[a][:, :3])
    out = []
    for n, V, t0 in proposals[:count]:
        U, t = fine6(big[a], big[b], T, V, t0, prior=0)
        P, Q = test[a], test[b]
        quality = joint(P, rotate(Q, U), t)
        t1 = inside(D[a], Q[:, :3] @ U.T + t)
        t2 = inside(D[b], (P[:, :3] - t) @ U)
        out.append(
            [
                float(quality),
                (t1 + t2) / min(len(P), len(Q)),
                a + b,
                U.tolist(),
                t.tolist(),
                n,
            ]
        )
    return out


def getdata(tags, base, step, rad):
    cs = {k: charts(model(base, k, 1.6, step), step, rad) for k in tags}
    F = [
        {i: model(base, i, s, h)[1] for i in tags}
        for s, h in ((1.25, 0.85), (1.4, 0.66))
    ]
    D = {i: depthsets(base, i) for i in tags}
    return cs, F, D


def free_links(base, untracked, step=1.6, rad=6.0, count=5):
    S = getdata(TAGS, base, step, rad)
    out = []
    for a, b in itertools.combinations(TAGS, 2):
        if a in untracked or b in untracked:
            out.extend(world(a, b, *S, count=count))
    return out


def stable(base, tracked, spacing=2.05):
    d = {k: tracked.get(k, [0.0, 0.0, 1.0]) for k in TAGS}
    state = extract(base, d, spacing)
    out = []
    for a, b in itertools.combinations(TAGS, 2):
        if a in tracked and b in tracked:
            out.extend(pair(a, b, state, nr=0.12, steps=60, number=8, prior=1000))
    return out


def links(base, rad=6.0, step=1.6, spacings=(2.05, 1.9, 2.2)):
    directions = json.loads((base / "directions.json").read_text())
    missing = set(TAGS) - directions.keys()
    # With no direction information, local height profiles must suggest full 3D rotations.
    proposals = free_links(base, missing, step, rad, 8)
    for spacing in spacings:
        proposals.extend(stable(base, directions, spacing))
    return proposals


if __name__ == "__main__":
    base = Path(sys.argv[1])
    rank, used, gap = attach(links(base), base)
    print("Assembly", used)
    (base / "answer.json").write_text(
        json.dumps(dict(span=rank[0][1].round(5).tolist()))
    )
