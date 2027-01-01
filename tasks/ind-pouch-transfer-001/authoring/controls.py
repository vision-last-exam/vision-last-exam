"""Valid-schema blind, packet, microphone and generic motion controls."""
from pathlib import Path
from itertools import permutations
import json
import subprocess
import sys

import cv2
import numpy as np
from scipy.io import wavfile
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT/"environment/assets"
sys.path[:0] = [str(ROOT/"solution"), str(ROOT/"tests")]
import align
import evaluate

cv2.setNumThreads(1)


def decode():
    cap = cv2.VideoCapture(str(MEDIA/"bench.mp4"))
    video = np.array([cap.read()[1] for _ in range(690)])
    cap.release()
    return (video[:300].reshape(5, 60, 128, 288, 3),
            video[300:600].reshape(5, 60, 128, 288, 3),
            video[600:].reshape(5, 18, 128, 288, 3))


def sift_pair(a, b, ratio):
    extractor = cv2.SIFT_create(contrastThreshold=.03)
    features = [extractor.detectAndCompute(im, None) for im in list(a)+list(b)]
    def count(first, second):
        u, v = first
        x, y = second
        neighbors = cv2.BFMatcher().knnMatch(v, y, k=2)
        matches = [p for p, q in neighbors if p.distance < ratio*q.distance]
        if len(matches) < 4:
            return 0
        src = np.float32([u[p.queryIdx].pt for p in matches])
        dst = np.float32([x[p.trainIdx].pt for p in matches])
        matrix, inliers = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=4)
        return int(inliers.sum()) if matrix is not None else 0
    votes = np.array([[count(i, j) for j in features[5:]] for i in features[:5]])
    return linear_sum_assignment(-votes)[1]


def motion_scores(a, b, env):
    def correlation(clips, offsets):
        traces = clips-clips.mean(axis=1, keepdims=True)
        traces /= np.maximum(np.linalg.norm(traces, axis=1, keepdims=True), 1e-9)
        window = env[:, offsets[:, None]+np.arange(60)]
        window -= window.mean(axis=-1, keepdims=True)
        window /= np.maximum(np.linalg.norm(window, axis=-1, keepdims=True), 1e-9)
        return np.einsum("pt,sjt->psj", traces, window)
    first = correlation(a, np.arange(103))
    last = correlation(b, np.arange(138, 241))
    starts = align.STARTS+align.SPACING
    scores = first[:, None, :, :, None]+last[None, :, :, np.minimum(starts, 240)-138]
    scores[..., starts > 240] = -np.inf
    return scores


def fixed_links(scores, links):
    linked = np.stack([scores[i, int(place[1])-1] for i, (_, place) in enumerate(links)])
    return align.assign(linked, links)[0]


def joint_motion(scores, flight_to_place):
    best = (-np.inf, None)
    table = scores.max(axis=(3, 4))
    for places in permutations(range(5)):
        matrix = table[np.arange(5), places]
        rows, cols = linear_sum_assignment(-matrix)
        merit = matrix[rows, cols].sum()
        if merit > best[0]:
            best = (merit, places)
    links = [(f"F{flight_to_place.argsort()[j]+1}", f"D{j+1}") for j in best[1]]
    return fixed_links(scores, links)


def vertical_order(batch, rect, cutoff):
    """Estimate subpixel drift from static gradients with brightness nuisance terms."""
    x, y, right, bottom = rect
    gray = batch[:, :, y:bottom, x:right].astype(np.float32) @ np.float32([.1, .6, .3])
    stable = gray.std(axis=1) < cutoff
    stills = [cv2.GaussianBlur(frame, (5, 5), 1.1) for frame in np.median(gray, axis=1)]
    shifts = np.zeros((5, 5))
    for i, first in enumerate(stills):
        for j in range(i+1, 5):
            second = stills[j]
            mask = cv2.erode(np.uint8(stable[i] & stable[j]), np.ones((3, 3), np.uint8)) > 0
            if mask.sum() < 10:
                continue
            mean = (first+second)/2
            design = np.stack([cv2.Sobel(mean, cv2.CV_32F, 1, 0)/8,
                               cv2.Sobel(mean, cv2.CV_32F, 0, 1)/8,
                               np.ones_like(mean), mean/127], axis=-1)[mask]
            target = (first-second)[mask]
            beta = np.zeros(4)
            for _ in range(6):
                wt = np.minimum(1., 2/(.05+abs(design@beta-target)))**2
                beta = np.linalg.lstsq(design*wt[:, None], target*wt, rcond=None)[0]
            shifts[i, j], shifts[j, i] = beta[1], -beta[1]
    return shifts.mean(axis=0).argsort()


def check_drift(pick, place, flight, truth):
    # Three patches used by a blind pilot that discovered a shared shift cue.
    patches = [(140, 0, 288, 77), (178, 0, 288, 91), (0, 0, 93, 100)]
    hits = []
    for margin in (0, 4, 8):
        boxes = [(x+margin, y+margin, r-margin, b-margin) for x, y, r, b in patches]
        for threshold in (4, 6, 8, 10, 12, 16, 24):
            ranks = [vertical_order(batch, box, threshold)
                     for batch, box in zip((pick, flight, place), boxes)]
            hits.append(sum(truth[f"P{i+1}"]["flight"] == f"F{j+1}" and
                            truth[f"P{i+1}"]["place"] == f"D{k+1}" for i, j, k in zip(*ranks)))
    print(f"Drift matches: {hits.count(5)}/21 complete, maximum {max(hits)}/5 chains")


def background_probe(pick, place, truth):
    # Test the real overlap of the two stage crops for a camera fingerprint.
    a, b = pick[:, :, :74, :152], place[:, :, 54:, 136:]
    means = [np.median(v, axis=1) for v in (a, b)]
    spread = np.maximum(*[v.astype(np.float32).mean(4).std(1).mean(0) for v in (a, b)])
    ca, cb = [m-m.mean(axis=0) for m in means]
    expected = [truth[f"P{i+1}"]["place"] for i in range(5)]
    for limit in (20, 35, 128):
        mask = spread < limit
        costs = ((ca[:, None]-cb[None])**2)[:, :, mask].mean(axis=(2, 3))
        order = linear_sum_assignment(costs)[1]
        hits = sum(f"D{j+1}" == label for j, label in zip(order, expected))
        print(f"Median overlap, spread < {limit}: {hits}/5 placement IDs")

    # Earlier exports retained a 29-frame encoder refresh. Even granting the
    # correct visual matches, can the old phase rule still recover the clock?
    for limit in (4, 6, 10, 12, 16, 24):
        phase = {}
        for kind, batch in (("P", pick), ("D", place)):
            for index, images in enumerate(batch):
                v = images.astype(np.float32)
                gray = v.mean(axis=-1)
                mask = (gray.mean(axis=0) > 20) & (gray.std(axis=0) < limit)
                if kind == "P":
                    mask[:40, :170] = False
                else:
                    mask[:35, :90] = False
                    mask[80:145, 45:300] = False
                trace = np.abs(np.diff(v[:, mask], axis=0)).mean(axis=(1, 2))
                phase[f"{kind}{index+1}"] = int(trace[:58].reshape(2, 29).mean(axis=0).argmax())
        hits = 0
        for key, row in truth.items():
            delta = round((row["placement_sample"]-row["pickup_sample"])/800)
            hits += (phase[key]-phase[row["place"]]-delta) % 29 == 0
        print(f"29-frame probe at {limit}: {hits}/5 inter-clip phases")


def run():
    gt = json.loads((ROOT/"tests/gt.json").read_text())
    assert {p.name for p in MEDIA.iterdir()} == {"microphone.wav", "bench.mp4"}
    def check(name, answer):
        result = evaluate.grade(answer, gt)
        rows = list(result["per_query"].values())
        fields = ["flight", "place", "sound"]
        values = [sum(row[key+"_correct"] for row in rows) for key in fields]
        print(f"{name:30s} {values}, full {result['correct_cycles']}/5, reward {result['reward']}")

    def canonical(sounds, delays, drops, flights, landing):
        return {"cycles": {f"P{i+1}": {
            "flight": f"F{flights[i]+1}", "place": f"D{drops[i]+1}", "sound": f"S{sounds[i]+1}",
            "pickup_ms": round(int(delays[i])*1000/30),
            "placement_ms": round(int(landing[i])*1000/30)} for i in range(5)}}

    identity = np.arange(5)
    check("text only", canonical(identity, [24]*5, identity, identity, [174]*5))
    packet_sizes = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=size",
        "-of", "csv=p=0", str(MEDIA/"bench.mp4")])
    sizes = np.array(packet_sizes.split(), float)
    print("Video packet sizes excluding the header-bearing first packet:", np.unique(sizes[1:]))
    assert len(sizes) == 690 and np.ptp(sizes[1:]) == 0
    pa, pb, pf = (sizes[:300].reshape(5, 60), sizes[300:600].reshape(5, 60), sizes[600:].reshape(5, 18))
    def ranks(traces):
        return np.argsort(traces.mean(axis=1))
    d = ranks(pb)[ranks(pa).argsort()]
    f = ranks(pf)[ranks(pa).argsort()]
    check("container only", canonical(identity, [24]*5, d, f, [174]*5))
    _, sound = wavfile.read(MEDIA/"microphone.wav")
    env = align.envelope(sound).reshape(5, 300, 40).mean(axis=2)
    early, late = env[:, :125].argmax(axis=1), env[:, 150:].argmax(axis=1)+150
    order = early.argsort()
    check("sound only", canonical(order, np.clip(early[order]-40, 0, 102), identity, identity,
                                  np.clip(late[order]-45, 0, 240)))
    links = [(f"F{i+1}", f"D{j+1}") for i, j in zip(f, d)]
    pa[0, 0] = np.median(pa)  # discard the first packet's extra header
    check("packet sizes plus audio", fixed_links(motion_scores(pa, pb, env), links))

    pick, place, flight = decode()
    background_probe(pick, place, gt["cycles"])
    check_drift(pick, place, flight, gt["cycles"])
    def difference(video):
        gray = np.array([[cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) for im in row] for row in video])
        diffs = np.abs(np.diff(gray.astype(np.int16), axis=1)).mean(axis=(2, 3))
        return np.pad(diffs, ((0, 0), (1, 0)), mode="edge")
    ma, mb = difference(pick), difference(place)
    matrices = [motion_scores(ma, mb, gaussian_filter1d(env, s, axis=1)) for s in (.4, .75, 1.2)]
    for ratio in (.65, .75, .8, .9):
        pf = sift_pair(pick[:, -1], flight[:, 0], ratio)
        fd = sift_pair(flight[:, -1], place[:, 0], ratio)
        links = [(f"F{j+1}", f"D{fd[j]+1}") for j in pf]
        for sigma, scores in zip((.4, .75, 1.2), matrices):
            check(f"SIFT {ratio} + motion {sigma}", fixed_links(scores, links))
            check(f"joint {ratio} + motion {sigma}", joint_motion(scores, fd))
    # Deliberately supply the visual grouping to test the remaining timing hurdle.
    check("known groups + frame diff", fixed_links(motion_scores(ma, mb, env), align.CHAINS))
    for s in (.4, .75, 1, 1.5):
        answer, affinity = align.align(sound, s)
        check(f"marked deformations sigma {s}", answer)
        if s == .75:
            print("Pickup by sound, strongest two-stage alignments")
            print(affinity.round(4))


if __name__ == "__main__":
    run()
