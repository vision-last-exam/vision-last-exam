import hashlib, numpy as np, json, sys


def check(ans, key):
    assert set(ans) == set(key)
    e = np.array([ans[k] - key[k] for k in key])
    assert e.shape == (10,) and np.isfinite(e).all()
    print("signed errors, degrees", e.round(5))
    rms = np.sqrt(np.mean(e**2))
    peak = abs(e).max()
    print("RMS and peak", rms, peak)
    return bool(rms <= 0.05 and peak <= 0.1)


def verify():
    key = json.load(open("key.json"))
    src = json.load(open("source.json"))
    survey = json.load(open("public/survey.json"))
    assert len(key) == len(src) == len(survey) == 10
    centers = {}
    for k, r in zip(survey, src):
        assert (
            hashlib.sha256(open("public/" + k + ".mp4", "rb").read()).hexdigest()
            == r["movie_sha256"]
        )
        T = np.array(r["poses"])
        v = survey[k]
        V = np.array(v["T"])
        W = V @ np.linalg.inv(T)
        assert np.max(np.abs(W - W[0])) < 4e-8
        # Check the width direction using all frames and the two physical corners.
        C = np.array(r["table_center"])
        C[2] += 0.5 * r["size"][2]
        a, b = [
            W @ np.r_[C + np.array([dx, 0, 0]), 1.0]
            for dx in [-r["size"][0] / 2, r["size"][0] / 2]
        ]
        assert (
            np.max(abs(np.rad2deg(np.arctan2((b - a)[:, 1], (b - a)[:, 0])) - key[k]))
            < 0.000002
        )
        center = ((a + b) / 2)[:, :3]
        assert np.max(abs(center[:, :2])) < 0.013 and np.max(abs(center[:, 2])) < 1e-7
        centers[k] = np.mean(center, axis=0).tolist()
    print("Verified 480 transforms and 10 widths")
    open("center.json", "w").write(json.dumps(centers))
    assert check(json.load(open("answer.json")), key)
    from pathlib import Path

    for part in [0, 1]:
        path = Path("sub" + str(part) + ".json")
        if path.exists():
            print("Frame parity", part)
            assert check(json.loads(path.read_text()), key)
    if Path("stability.json").exists():
        trials = json.load(open("stability.json"))
        dk = np.array([[estimate[k] - key[k] for k in key] for estimate in trials])
        assert dk.shape == (8, 10)
        r, m = np.sqrt(np.mean(dk**2, 1)).max(), abs(dk).max()
        assert r <= 0.05 and m <= 0.1
        print("Eight leave-one-burst-out estimates. Worst RMS", r, "peak", m)
    if len(sys.argv) > 1:
        print("blind correct", check(json.load(open(sys.argv[1])), key))


if __name__ == "__main__":
    verify()
