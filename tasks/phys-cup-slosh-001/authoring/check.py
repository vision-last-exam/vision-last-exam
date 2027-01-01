"""Verify inputs and replay the frozen guesses through the task verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

from metadata import metadata_only

here = Path(__file__).resolve().parent
root = here.parent
assets = root / "environment" / "assets"
verifier = runpy.run_path(str(root / "tests" / "evaluate.py"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def groups(answer):
    by_log = {}
    for strip in sorted(answer):
        by_log.setdefault(answer[strip], []).append(strip)
    assert len(by_log) == 15
    assert all([key[0] for key in pair] == ["L", "R"] for pair in by_log.values())
    return by_log


def check(verbose):
    hashes = {"instruction.md": digest(root / "instruction.md")}
    for p in assets.rglob("*"):
        if p.is_file():
            hashes["workspace/" + p.relative_to(assets).as_posix()] = digest(p)
    assert hashes == read(here / "manifest.json")
    runs = read(here / "runs.json")
    assert runs["manifest_sha256"] == digest(here / "manifest.json")
    assert metadata_only(assets) == read(here / "metadata_only.json")
    fixed = {f"{bank}{i:02}": f"M{i:02}" for bank in "LR" for i in range(1, 16)}
    assert fixed == read(here / "text_only.json")

    gold = read(root / "tests" / "gt.json")
    recorded = groups(gold)
    for name in [*runs["visual_runs"], "text_only", "metadata_only"]:
        row = runs[name]
        path = here / (name + ".json")
        assert digest(path) == row["answer_sha256"]
        reward, result = verifier["grade"](path)
        assert reward == row["reward"]
        assert result == {"correct": row["correct"], "total": row["total"]}
        print(f"{name}  {result['correct']}/{result['total']} strips  reward={reward}")
        pred = verifier["load"](path)
        guessed = groups(pred)
        assert set(guessed) == set(recorded)
        if name not in runs["visual_runs"]:
            continue
        assert row["manifest_sha256"] == runs["manifest_sha256"]
        assert row["input_files_checked"] == len(hashes) and row["inputs_unchanged"]
        assert row["one_use_per_bank"] and row["trip_count"] == len(recorded)
        assert row["per_side"] == {s: sum(k[0] == s and pred[k] == v for k, v in gold.items()) for s in "LR"}
        assert row["errors"] == {k: {"predicted": pred[k], "recorded": v}
                                  for k, v in gold.items() if pred[k] != v}
        pairs = sum(pair in recorded.values() for pair in guessed.values())
        exact = sum(recorded[key] == guessed[key] for key in recorded)
        assert (pairs, exact) == (row["paired_windows"], row["complete_trips"])
        print(f"  {pairs}/15 window pairs  {exact}/15 complete trips")
        if verbose:
            print("  log  recorded  predicted")
            for key in sorted(recorded):
                print(" ", key, *recorded[key], " ", *guessed[key],
                      "" if recorded[key] == guessed[key] else "*")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trips", action="store_true", help="Show the two windows for each motion.")
    check(parser.parse_args().trips)
