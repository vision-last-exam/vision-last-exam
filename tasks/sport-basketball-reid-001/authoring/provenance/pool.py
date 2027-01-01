"""Run after generate.py to remove the clip and time labels of follow-up frames."""

import json
from pathlib import Path
from random import Random


def pool(task):
    assets = task / "environment" / "assets"
    manifest = assets / "proposals.json"
    truth = task / "tests" / "gt.json"
    trials = json.loads(manifest.read_text())["trials"]
    associations = json.loads(truth.read_text())["clips"]
    names = [f"S{i:02d}" for i in range(1, 21)]
    Random(924780).shuffle(names)
    anchors, snapshots, answers = {}, {}, {}
    for trial in trials:
        clip = trial["id"]
        anchors[clip] = trial["frames"][0]
        answers[clip] = {}
        for index, frame in enumerate(trial["frames"][1:], 1):
            name = names.pop()
            for item in frame["proposals"]:
                crop = assets / item["crop"]
                item["crop"] = f"{name}_{item['label']}.png"
                crop.rename(assets / item["crop"])
            snapshots[name] = frame
            key = f"frame_{index}"
            answers[clip][key] = {"snapshot": name, "players": associations[clip][key]}
    public = {"anchors": anchors, "snapshots": dict(sorted(snapshots.items()))}
    manifest.write_bytes((json.dumps(public, indent=2) + "\n").encode())
    truth.write_bytes((json.dumps({"clips": answers}, indent=2) + "\n").encode())


if __name__ == "__main__":
    pool(Path("sport-basketball-reid-001"))
