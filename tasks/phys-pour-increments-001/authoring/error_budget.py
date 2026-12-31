"""Decompose the centroid model's signed errors after prediction is complete."""

import json
import sys
from pathlib import Path


from audit import A, CONFIG, SCALE, fit, source


def budget(directory):
    recorded = json.loads((A / "audit.json").read_text())
    optical = json.loads((A / "readouts.json").read_text())
    items = json.loads((A / "centroid_estimator.json").read_text())["items"]
    slope, intercept = recorded["calibration_line"]

    def row(freq):
        return slope * (500 / freq) ** 2 + intercept

    result = {}
    for k, (camera, _, end, *_) in enumerate(CONFIG["questions"]):
        name = f"q{k:02d}"
        early, late = optical[name]["median"]
        _, wav, sample = source(directory, CONFIG["camera"][str(camera)])
        c = sample[end]
        clean = fit(wav[c - 34560 : c + 34560].astype(float))[0]
        demixed = recorded["test_pitch_hz"][k]
        terms = {
            "early_image_ml": (recorded["start_rows"][k] - early) * SCALE,
            "isolated_acoustic_inference_ml": (late - row(clean)) * SCALE,
            "conditioning_and_separation_ml": (row(clean) - row(demixed)) * SCALE,
        }
        # The archived frequency is rounded to 0.001 Hz and GT to 0.01 mL.
        error = items[name]["predicted_ml"] - items[name]["target_ml"]
        assert abs(sum(terms.values()) - error) < 0.01
        result[name] = {i: round(float(v), 4) for i, v in terms.items()}
    return result


if __name__ == "__main__":
    print(json.dumps(budget(Path(sys.argv[1])), indent=2, allow_nan=False))
