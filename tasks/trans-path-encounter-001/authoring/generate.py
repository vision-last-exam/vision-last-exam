"""Render time-synchronized, bearing-only sensor diagrams from UCI 536."""

import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from choose import ITEMS, ask, maskgen, score, search
from select_sites import PHI, SEEDS, SITES, views

P = Path(__file__).resolve().parent
S = P / "ready"
(S / "input").mkdir(exist_ok=True, parents=True)
M = 896
O = np.array([448.0, 466.0])
R = 367
BG = (38, 28, 16)
LINE = (84, 64, 43)
FAINT = (127, 105, 79)
WHITE = (242, 235, 223)
MARK = (193, 231, 63)
PINK = (146, 90, 255)


def text(im, msg, pos, scale=0.84, col=WHITE, thick=2):
    cv2.putText(im, msg, pos, cv2.FONT_HERSHEY_SIMPLEX, scale, col, thick, cv2.LINE_AA)


def at(angle, r):
    return tuple(
        np.rint(O + r * np.array([np.sin(angle), -np.cos(angle)])).astype("int32")
    )


def base():
    im = np.full((M, M, 3), BG, np.uint8)
    cv2.rectangle(im, (8, 8), (M - 9, M - 9), LINE, 2)
    cv2.circle(im, tuple(O.astype(int)), R, LINE, 2, cv2.LINE_AA)
    cv2.circle(im, tuple(O.astype(int)), 6, WHITE, -1, cv2.LINE_AA)
    return im


def mapframe(num, sid, sites):
    im = base()
    text(im, "S%02d     ID %02d" % (num, sid), (34, 57), 1.04)
    text(im, "STATION MAP", (574, 54), 0.83)
    for k in range(24):
        cv2.line(im, at(PHI[k], 340), at(PHI[k], 358), FAINT, 2, cv2.LINE_AA)
    cv2.rectangle(
        im,
        tuple((O - 248).astype(int)),
        tuple((O + 248).astype(int)),
        FAINT,
        2,
        cv2.LINE_AA,
    )
    for i, k in enumerate(sites):
        center = at(PHI[k], R)
        cv2.line(im, at(PHI[k], 20), at(PHI[k], R - 40), LINE, 2, cv2.LINE_AA)
        if i == 0:
            poly = np.array([[0, -33], [29, 19], [-29, 19]], "int32")
        elif i == 1:
            poly = np.array([[-24, -24], [24, -24], [24, 24], [-24, 24]], "int32")
        else:
            poly = np.array([[0, -33], [33, 0], [0, 33], [-33, 0]], "int32")
        cv2.fillConvexPoly(im, poly + np.array(center, "int32"), MARK, cv2.LINE_AA)
        cv2.circle(im, center, 6, BG, -1, cv2.LINE_AA)
    text(
        im,
        "24 POSTS     /     15 DEG STEPS     /     TOP = 0",
        (40, 865),
        0.62,
        WHITE,
        1,
    )
    return im


def dial(s, site, pts, t, ids):
    im = base()
    text(im, ["TRIANGLE", "SQUARE", "DIAMOND"][s], (35, 55), 0.94)
    text(im, "BEARING   x3", (622, 55), 0.78)
    for r in (168, 217, 291):
        cv2.circle(im, tuple(O.astype(int)), r, LINE, 1, cv2.LINE_AA)
    for k in range(72):
        angle = k * np.pi / 36
        cv2.line(
            im,
            at(angle, R + 4),
            at(angle, R + (18 if k % 6 == 0 else 9)),
            FAINT,
            2,
            cv2.LINE_AA,
        )
    cv2.line(im, at(0, 10), at(0, R - 4), FAINT, 2, cv2.LINE_AA)
    for i in ids:
        u = pts[i] - SITES[site]
        bore = -SITES[site]
        angle = 3 * np.arctan2(bore[0] * u[1] - bore[1] * u[0], np.dot(bore, u))
        assert abs(angle) < np.pi

        def fine(r):
            return tuple(
                np.rint(
                    256 * (O + r * np.array([np.sin(angle), -np.cos(angle)]))
                ).astype("int32")
            )

        color = PINK if t == 0 and i == 0 else MARK
        cv2.line(im, fine(202), fine(354), color, 7, cv2.LINE_AA, 8)
    text(im, "BORESIGHT UP     /     CLOCKWISE POSITIVE", (40, 865), 0.62, WHITE, 1)
    return im


def build():
    possible = search()
    visibility = {}
    diags = {}
    answer = {}
    rows = []
    plan = []
    for num, kt in enumerate(ITEMS, 1):
        key, t = kt
        _, (_, _, ids, *_), v, u = next(x for x in possible if x[1][:2] == kt)
        v = v[::4]
        vis = maskgen(SEEDS[num - 1])
        l, m, ij = ask(v, vis)
        local, turns, sites, g = views(v, vis, num)
        # Vary the first-frame reference so the positive path labels cover A, B, and C.
        if num in (2, 6):
            turns[0] = (turns[0] + 2) % 4
            local[0] = -local[0]
            sites[0] = (sites[0] + 12) % 24
        show = np.r_[1, np.random.default_rng(num + 661).permutation(np.arange(2, 12))]
        legend = {0: "P", **dict(zip(np.argsort(local[0][1:, 0]) + 1, "ABC"))}
        labels = (
            ["-".join("%02d" % n for n in show)]
            + [legend[j] for j in l[:3]]
            + ["".join(legend[j] for j in np.argsort(local[-1][:, 0])), legend[l[3]]]
        )
        topic = f"S{num:02}"
        visibility[topic] = ["".join(legend[k] for k in np.flatnonzero(z)) for z in vis]
        diags[topic] = dict(
            turns=turns.tolist(), posts=sites.tolist(), margins=g.tolist()
        )
        answer[topic] = labels
        E = score(np.where(vis[:, :, None], v, np.nan))
        dx = min(np.diff(np.sort(local[t][:, 0])).min() for t in (0, -1))
        rows.append(
            [
                topic,
                key,
                t / 10,
                *(ids[j - 1] for j in sorted(range(1, 4), key=lambda j: legend[j])),
                SEEDS[num - 1],
                *labels,
                int(ij[0]) + 1,
                int(ij[1]) + 1,
                *m.round(2),
                round(E, 3),
                round(dx, 2),
                *g.min(0).round(4),
            ]
        )
        print(topic, labels, round(dx, 2), g.min(0).round(3), flush=True)
        plan.append((num, show, sites, local, vis))
    with (P / "records.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "scene",
                "P",
                "first_s",
                "A",
                "B",
                "C",
                "visibility_seed",
                "order",
                "path",
                "same_frame",
                "first",
                "end",
                "outage",
                "P_sample",
                "Q_sample",
                "path_gap",
                "sync_gap",
                "outage_gap",
                "lead_gap",
                "cost_1000",
                "order_gap",
                "min_angle_deg",
                "min_eigenvalue",
                "wrong_triplet_lower_bound",
            ]
        )
        w.writerows(rows)
    for path, obj in [
        (P / "visible.json", visibility),
        (P / "views.json", diags),
        (S / "answer.json", answer),
    ]:
        path.write_text(json.dumps(obj, indent=2) + "\n")
    dest = S / "input" / "traffic.mp4"
    writer = cv2.VideoWriter(
        str(dest), cv2.VideoWriter_fourcc(*"avc1"), 10, (M * 2, M * 2)
    )
    assert writer.isOpened()
    for num, show, sites, local, vis in plan:
        for t in np.argsort(show):
            cells = [mapframe(num, show[t], sites[t])] + [
                dial(s, k, local[t], t, np.flatnonzero(vis[t]))
                for s, k in enumerate(sites[t])
            ]
            image = np.vstack([np.hstack(cells[:2]), np.hstack(cells[2:])])
            for _ in range(4):
                writer.write(image)
    writer.release()
    print(dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    build()
