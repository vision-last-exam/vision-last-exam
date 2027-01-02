"""One additional instrument panel with every stream keyed by the original PR."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scipy.io import wavfile
import numpy as np
import experiment
import streams
from plan import plan
from loading import loads

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
sys.path.insert(0, str(root / "tests"))
import decode as d  # noqa: E402
from evaluate import grade  # noqa: E402

key = "221749c6fffb8dc617ddc3ce247c1101e7b2c9a5"


def check_switches(capture, rigs, bank, transmissions, polarities):
    # Stop after switch inference. Skip the subsequent command search.
    stats = {}
    with patch.object(d, "recover", return_value=None):
        d.infer(capture, rigs, bank, stats=stats)
    found = d.recover_shutters(capture[0])
    order = (found.reshape(16, -1) @ transmissions.reshape(16, -1).T).argmax(1)
    assert np.max(abs(found - transmissions[order])) < 1e-5
    dots = abs((np.asarray(stats["masks"]) * polarities[order]).sum(1))
    return ((12 - dots) / 2).astype(int).tolist()


def run(switches_only=False):
    _, pcm = wavfile.read(root / "environment/assets/bank.wav")
    with TemporaryDirectory() as tmp:
        logs = Path(tmp)
        with (
            patch.object(streams, "REVISION", key),
            patch.object(experiment, "HERE", logs),
        ):
            commands = plan()
            panel = loads()
            polarities = experiment.polarities()
            for name, data in [("drives", commands), ("loads", panel)]:
                (logs / (name + ".json")).write_text(json.dumps(data))
            # A new panel can exceed the two-page storage range. Retain
            # every count in memory, including overflows, and report them.
            det = experiment.detector
            transmissions = det.transmit(
                experiment.gates(streams.stream(7)), det.offsets(streams.stream(9))
            )
            optics, excitation, camera, counter = [
                streams.stream(i) for i in [5, 6, 8, 10]
            ]
            images = []
            movies = []
            for cmd, load, clock in zip(
                commands, panel, experiment.schedule(), strict=True
            ):
                u, energy = experiment.evolve(
                    pcm.reshape(32, 1600), cmd, load, clock, excitation
                )
                mu = 2**24 * (energy * transmissions).sum(0) / 1e8
                images.append(np.rint(counter.poisson(64 * mu) / 64))
                movies.append(np.stack(list(experiment.observe(u, optics, camera))))
        capture = det.flat(transmissions), np.stack(images)
        over = int((capture[1] >= 2**32).sum())
        print("Overflow", over, file=sys.stderr, flush=True)
        bank = pcm.reshape(32, 1600).astype(float) / 32768
        reference = [t["sites"] for t in commands]
        imgs = movies
        rigs = []
        for index, img in enumerate(imgs):
            rigs.append(d.calibrate(img)[:3])
            print("Fit", index + 1, file=sys.stderr, flush=True)
        matches = []
        for (c, m, k), command, rig in zip(rigs, commands, panel, strict=True):
            matches.append(
                bool(
                    c == command["speed"]
                    and np.array_equal(m, rig["mass"])
                    and np.array_equal(k, rig["spring"])
                )
            )
        print("Calibration", matches, file=sys.stderr, flush=True)
        if switches_only:

            def offsets(cal):
                return check_switches(capture, cal, bank, transmissions, polarities)

            actual = [
                (cmd["speed"], np.array(r["mass"]), np.array(r["spring"]))
                for cmd, r in zip(commands, panel, strict=True)
            ]
            return dict(
                key=key,
                storage="in-memory wide counter",
                overflow_pixels=over,
                calibrations=matches,
                wrong_signs_per_row=offsets(rigs),
                wrong_signs_per_row_given_mechanics=offsets(actual),
            )
        answers = d.infer(capture, rigs, bank)
        score = grade(answers, reference)
        return dict(
            key=key,
            storage="in-memory wide counter",
            overflow_pixels=over,
            calibrations=matches,
            points=score["correct_points"],
            per_trial=[r["hits"] for r in score["trials"]],
            reward=score["reward"],
        )


if __name__ == "__main__":
    print(json.dumps(run("--switches" in sys.argv), indent=2))
