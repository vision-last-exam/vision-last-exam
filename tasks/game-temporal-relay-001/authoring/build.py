"""Reproduce the revised log from the archive timestamps, pose samples and frozen design."""
from pathlib import Path
import hashlib, json, sys
import numpy as np
from schedule import poses

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    src = root / "authoring"
    assert (
        digest(assets / "scan.avi")
        == "22633bd1e068e2e34631d14c351e8e24c6253a8a3aa3cbb2905adcae2e12b4df"
    )
    assert (
        digest(src / "rgb.txt")
        == "69dd8458e19acc45d7aa89ec4b0bc25ba872a7070ee049a272ac73771fa2f2ea"
    )
    assert (
        digest(src / "mocap.txt")
        == "de1c4f91685f7ce0ec5bdc644f5aec007affc4d51b3476ddc946cbf21e48b166"
    )
    t = np.loadtxt(src / "rgb.txt", usecols=0)
    g = np.loadtxt(src / "mocap.txt")
    s = json.loads((src / "schedule.json").read_text())
    R, C = poses(g, t[:-1])
    ids = np.asarray(s["survey"])[np.rint(np.linspace(0, 11, 4)).astype(int)]
    p = dict(
        K=[[517.3, 0, 318.6], [0, 516.5, 255.3], [0, 0, 1]],
        D=[0.2624, -0.9531, -0.0054, 0.0026, 1.1633],
        times_s=(t - t[0]).round(6).tolist(),
        centres_m=C.tolist(),
        survey=[dict(frame=int(j), R=R[j].tolist()) for j in ids],
        caches=s["caches"],
        pulses=s["pulses"],
    )
    reference = json.loads((assets / "log.json").read_text())
    for name in ["centres_m", "survey"]:
        f = lambda v: [m["R"] for m in v] if name == "survey" else v
        np.testing.assert_allclose(f(p[name]), f(reference[name]), rtol=0, atol=1e-10)
    assert [m["frame"] for m in p["survey"]] == [
        m["frame"] for m in reference["survey"]
    ]
    assert {k: v for k, v in p.items() if k not in ["survey", "centres_m"]} == {
        k: v for k, v in reference.items() if k not in ["survey", "centres_m"]
    }
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(p, indent=1) + "\n")
    print("Verified video, calibration, centre samples, rotations and schedule.")


if __name__ == "__main__":
    main()
