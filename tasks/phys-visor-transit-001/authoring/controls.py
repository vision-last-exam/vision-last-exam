"""Calibration check and non-visual / single-exposure controls on the public files."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT/"environment/assets"
sys.path[:0] = [str(ROOT/"solution"), str(ROOT/"tests")]
import decode
import evaluate


def run():
    truth = json.loads((ROOT/"tests/gt.json").read_text())
    sensor, direct = decode.read(MEDIA)
    estimates, centers, lag = decode.estimate(sensor, direct, np.arange(4))
    print("Calibration holdouts (one paired pass omitted from both fits):")
    for k in range(4):
        pred, _, _ = decode.estimate(sensor, direct, np.delete(np.arange(4), k))
        print(k, round(np.linalg.norm(pred[k]-direct[k])/np.linalg.norm(direct[k]), 4))

    def probe(name, curves, signs, frames):
        pred = {}
        for i in range(16):
            a, b = np.rint(1000*np.clip(curves[i].T, 0, 1)).astype(int).tolist()
            pred[f"{i+1:02}"] = dict(upper=a, lower=b, direction="down" if signs[i] > 0 else "up",
                                      frame=int(frames[i]))
        log = evaluate.grade({"passes": pred}, truth)
        print(f"{name:26s} local {log['local_passes']:2d}/16, joint "
              f"{log['joint_relative_error']:.3f}, reward {log['reward']}")
        return log["reward"]

    # No text sidecars. Probe cannot use image pixels in the prompt/packet rows.
    assert sorted(p.name for p in MEDIA.iterdir()) == ["calibration.mp4", "receiver.mp4"]
    quiet = np.zeros((16, 24, 2))
    probe("prompt only", quiet, np.ones(16), [12]*16)
    packets = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "packet=size", "-of", "csv=p=0", str(MEDIA/"receiver.mp4")])
    size = np.array(packets.split(), float).reshape(20, 24)
    size[:, 0] = 0
    z = size/np.linalg.norm(size, axis=1, keepdims=True)
    nearest = np.argmax(z[4:]@z[:4].T, axis=1)
    probe("packet metadata", quiet, np.array([1,-1,1,-1])[nearest],
          np.array([7,8,13,12])[nearest])
    probe("packet plus calibration", direct[nearest], np.array([1,-1,1,-1])[nearest],
          np.array([7,8,13,12])[nearest])

    # Give the controls the reference phase decisions to isolate the two-zone inversion.
    probe("duplicate common trace", np.repeat(estimates[4:].mean(2, keepdims=True), 2, axis=2),
          lag[4:], centers[4:])
    # Estimate each exposure on its own from the four color regions and the shoulder. No temporal model.
    train, query, target = sensor[:4].reshape(-1, 5), sensor[4:].reshape(-1, 5), direct.reshape(-1, 2)
    dist = ((query[:, None]-train[None])**2).sum(axis=2)
    for k in (1, 3, 5, 9):
        values = target[dist.argsort(axis=1)[:, :k]].mean(axis=1)
        probe(f"frame KNN k={k}", values.reshape(16, 24, 2), lag[4:], centers[4:])
    for penalty in (.01, .1, 1, 10, 100):
        matrix = np.linalg.solve(train.T@train+penalty*np.eye(5), train.T@target)
        probe(f"frame ridge {penalty}", (query@matrix).reshape(16, 24, 2), lag[4:], centers[4:])
    probe("two-zone transit fit", estimates[4:], lag[4:], centers[4:])


if __name__ == "__main__":
    run()
