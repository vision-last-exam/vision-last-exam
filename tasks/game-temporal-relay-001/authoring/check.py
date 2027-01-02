"""Independent set replay and exhaustive two-event audit. No solver imports."""
from pathlib import Path
import numpy as np, json, itertools as it
from scipy.spatial.transform import Rotation, Slerp

root = Path(__file__).resolve().parents[1]
folder = root / "authoring"
log = json.loads((root / "environment/assets/log.json").read_text())
spec = json.loads((folder / "schedule.json").read_text())
truth = json.loads((root / "tests/gt.json").read_text())
frames = np.array([u["frame"] for u in log["pulses"]])
ts = np.loadtxt(folder / "rgb.txt", usecols=0)
g = np.loadtxt(folder / "mocap.txt")
slerp = Slerp(g[:, 0], Rotation.from_quat(g[:, 4:]))
caches = np.array(log["caches"])
n = len(caches)
tips = np.array([u["tips"] for u in log["pulses"]])


def poses(t):
    return (
        slerp(t).as_matrix(),
        np.array([np.interp(t, g[:, 0], v) for v in g[:, 1:4].T]).T,
    )


def events(t):
    r, x = poses(t)
    pts = (np.einsum("tij,tkj->tki", r, tips) + x[:, None, :]).reshape(-1, 3)
    dist = np.linalg.norm(pts[:, None] - caches, axis=2)
    sel = dist.argmin(1)
    sep = np.linalg.norm(caches[sel, None] - caches, axis=2)
    num = dist**2 - np.min(dist**2, axis=1)[:, None]
    gap = np.divide(num, 2 * sep, out=np.full_like(num, np.inf), where=sep > 0)
    return sel.reshape(-1, 2), gap.min(1)


def play(links, skip=()):
    stores = [{j} for j in range(n)]
    for j, (u, v) in enumerate(links, 1):
        if j not in skip:
            tmp = stores[u].union(stores[v])
            stores[u] = tmp.copy()
            stores[v] = tmp.copy()
    return stores


def witness(links, record, receiver, skip=()):
    paths = {record: []}
    for j, (u, v) in enumerate(links, 1):
        if j in skip:
            continue
        if v in paths and u not in paths:
            paths[u] = paths[v] + [(j, v, u)]
        elif u in paths and v not in paths:
            paths[v] = paths[u] + [(j, u, v)]
    return paths.get(receiver)


def run():
    assert len(ts) == 640 and len(frames) == 104 and (np.diff(frames) > 0).all()
    assert not set(frames) & {u["frame"] for u in log["survey"]}
    assert np.max(abs(ts - ts[0] - log["times_s"])) < 1e-6
    assert spec["pulses"] == log["pulses"] and spec["caches"] == log["caches"]
    assert not set(spec["survey"]) & set(frames)
    assert np.allclose(poses(ts[:-1])[1], log["centres_m"], atol=1.0e-9, rtol=0)
    assert [o["frame"] for o in log["survey"]] == [15, 178, 393, 627]
    for o in log["survey"]:
        r, x = poses([ts[o["frame"]]])
        assert np.allclose(r[0], o["R"], atol=1.0e-9, rtol=0)
    t = ts[frames]
    contacts, margins = events(t)
    assert np.diff(g[:, 0])[np.searchsorted(g[:, 0], t) - 1].max() <= 0.025
    assert (contacts[:, 0] != contacts[:, 1]).all()
    worst = margins.min()
    limit = 0.02 + 2 * np.max(np.linalg.norm(tips, axis=-1)) * np.sin(np.deg2rad(0.5))
    print(
        "Mocap sample interval enclosing a pulse (s), max",
        np.diff(g[:, 0])[np.searchsorted(g[:, 0], t) - 1].max(),
    )
    print(
        "Minimum tip-to-bisector distance (m)",
        worst,
        "translation plus rotation bound",
        limit,
    )
    assert worst > max(0.060, limit)
    for shift in [-0.02, -0.01, 0.01, 0.02]:
        k, gap = events(t + shift)
        assert np.array_equal(k, contacts)
        print(
            "Time shift",
            shift,
            "matching links",
            int((k == contacts).all(1).sum()),
            "minimum margin",
            round(gap.min(), 5),
        )
    links = list(map(tuple, contacts.tolist()))
    full = play(links)
    edges = set(map(frozenset, links))
    safe = {i for i in range(1, len(links) + 1) if play(links, [i]) == full}
    results = []
    allpairs = 0
    for i, j in it.combinations(range(1, len(links) + 1), 2):
        allpairs += 1
        if i not in safe or j not in safe:
            continue
        if set(links[i - 1]) & set(links[j - 1]):
            continue
        if {
            frozenset(edge) for pos, edge in enumerate(links, 1) if pos not in (i, j)
        } != edges:
            continue
        outcome = play(links, (i, j))
        miss = [[v, p] for v in range(n) for p in sorted(full[v] - outcome[v])]
        results.append((len(miss), [i, j], miss))
    results.sort(reverse=True)
    print(
        "Active nodes",
        len(set(contacts.flatten())),
        "links",
        len(edges),
        "intact memberships",
        sum(map(len, full)),
    )
    print(
        "Single harmless events",
        len(safe),
        "all pairs",
        allpairs,
        "eligible",
        len(results),
        "positive loss",
        sum(a[0] > 0 for a in results),
    )
    print("Top pairs", [(a[0], a[1]) for a in results[:6]])
    assert results[0][0] > results[1][0]
    loss, best, miss = results[0]
    assert dict(counts=list(map(len, full)), pair=best, missing=miss) == truth
    for j in best:
        print(
            "Outage",
            j,
            "frame",
            frames[j - 1],
            "seconds",
            round(t[j - 1] - ts[0], 6),
            "link",
            links[j - 1],
        )
    for s in [[], best[:1], best[-1:], best]:
        print("Record 41 to receiver 24 skipping", s, witness(links, 41, 24, s))
    print(
        "Deletion leaves static edge set identical:",
        {frozenset(edge) for pos, edge in enumerate(links, 1) if pos not in best}
        == edges,
    )
    assert witness(links, 41, 24, best) is None
    assert sum(map(len, play(links, best))) == sum(map(len, full)) - loss


if __name__ == "__main__":
    run()
