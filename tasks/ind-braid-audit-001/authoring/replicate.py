"""Run a replication with new peaks, station ring and commands on the same lot.

Recompute the full camera pipeline and run the released solver in a temporary directory. The original lot
is never written. This diagnostic is separate from the official task score.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import generate as sim
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
INDEX = 2 if "--third" in sys.argv else int("--second" in sys.argv)
REPEAT = 92640517 + INDEX


def experiment(folder):
    design, imaging, cloth, camera = [
        np.random.default_rng(s) for s in np.random.SeedSequence(sim.LOT_SEED).spawn(4)
    ]
    events, target = sim.make_lot(design)
    runout, lay, settings = sim.machine_settings(imaging)
    candidate = np.random.default_rng(REPEAT).uniform(9, 17, sim.N)
    values = np.copysign(candidate, lay[:, 1])
    lay[:, 1] = np.deg2rad(values)
    settings["peak_deg"] = values.tolist()
    pressure, program = sim.controls(seed=781234 + INDEX)
    target.update(
        settings,
        panel=sim.panel_record(),
        relay=sim.relay_record(),
        **sim.factory(),
        **program,
    )
    job = folder / "workspace"
    job.mkdir()
    from reader import generate as optical

    optical.record(target)
    optical.generate(job, target)
    spec = [
        (face, j * stride) for face, count, stride in sim.SCANS for j in range(count)
    ]
    ids = iter(camera.permutation(6 * len(spec)) + 1)
    for k in imaging.permutation(len(spec)):
        side, start = spec[k]
        shot = sim.render(events, start, side, imaging, runout, cloth, lay, pressure)
        for field in sim.fields(sim.readout(shot, start, side), camera):
            field.save(
                job / f"scan_{next(ids):02d}.jpg",
                qtables=sim.quantization(),
                subsampling=0,
                optimize=True,
            )
    env = dict(os.environ, VLE_PYTHON=sys.executable, VLE_WORKSPACE_DIR=str(job))
    subprocess.run(["bash", ROOT / "solution/solve.sh"], env=env, check=True)
    result = job / "answer.json"
    y = json.loads(result.read_text())
    target = {"primary": target["primary"]}
    assert y == target
    truth = folder / "original_settings.json"
    truth.write_text(json.dumps(target))
    subprocess.run(
        [
            sys.executable,
            ROOT / "tests/evaluate.py",
            truth,
            result,
            folder / "reward.txt",
            folder / "verdict.json",
        ],
        check=True,
    )
    assert (folder / "reward.txt").read_text().strip() == "1"


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        experiment(Path(folder))
