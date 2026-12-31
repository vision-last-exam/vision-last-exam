"""Run with python3 regression.py TASK_ROOT from a writable scratch directory."""

import argparse
import json
import os
import runpy
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path


def cases(key):
    """Yield (group, payload, expected format, expected reward)."""
    raw = json.dumps(key).encode()
    yield "canonical", raw, True, 1
    yield "whitespace", json.dumps(key, indent=2).encode() + b"\r\n", True, 1
    yield "negative_zero", raw.replace(b" 0,", b" -0,"), True, 1
    for data in (
        b"",
        b" \t\r\n",
        b"{}",
        b"[]",
        b"null",
        b"false",
        b"1",
        b'"[]"',
        b'{"k":0,"k":1}',
        b'{"k":0," k ":1}',
        b'{"chain":' + raw + b"}",
        raw[:-1],
        raw + b"0",
        raw + raw,
        raw + b"\xff",
        raw + b"\x00",
        b"[" * 2000 + b"]" * 2000,
    ):
        yield "document", data, False, 0

    def mutate(values, index, replacement, group, valid=False):
        saved = values[index]
        values[index] = replacement
        data = json.dumps(chain, allow_nan=True).encode()
        values[index] = saved
        return group, data, valid, 0

    chain = json.loads(raw)
    for i, row in enumerate(chain):
        yield "missing_row", json.dumps(chain[:i] + chain[i + 1 :]).encode(), False, 0
        yield "extra_row", json.dumps(chain + [row]).encode(), False, 0
        for bad in (None, {}, "[]", row[:-1], row + [1]):
            yield mutate(chain, i, bad, "row_shape")
        for col in range(2, len(row)):
            starts = row[col]
            for bad in (None, {}, 1, False, starts[:-1], starts + [0]):
                yield mutate(row, col, bad, "block_shape")
            for j in range(1, 7):
                swapped = starts.copy()
                swapped[0], swapped[j] = swapped[j], swapped[0]
                yield mutate(row, col, swapped, "block_order", True)
        for col in range(min(len(row), 2)):
            limit = len(chain) - col
            for replacement in range(limit + 2):
                if replacement != row[col]:
                    yield mutate(row, col, replacement, "record_id")
            for j in range(i + 1, limit):
                other = chain[j]
                row[col], other[col] = other[col], row[col]
                yield "id_swap", json.dumps(chain).encode(), True, 0
                row[col], other[col] = other[col], row[col]

        for values, width in [(row, min(len(row), 2))] + [(s, 7) for s in row[2:]]:
            for j in range(width):
                old = values[j]
                for bad in (True, False, None, str(old), float(old), [], {}):
                    yield mutate(values, j, bad, "wrong_type")
                for bad in (float("nan"), float("inf"), -float("inf")):
                    yield mutate(values, j, bad, "special")
                if values is row:
                    continue
                for replacement in range(-1, 21):
                    if replacement == old:
                        continue
                    others = values[:j] + values[j + 1 :]
                    if not 0 <= replacement <= 19:
                        group = "out_of_range"
                    elif replacement in others:
                        group = "duplicate_slot"
                    elif any(abs(replacement - n) == 1 for n in others):
                        group = "overlap"
                    else:
                        group = "legal_wrong_slot"
                    yield mutate(
                        values, j, replacement, group, group == "legal_wrong_slot"
                    )

    for token in (
        b"1e0",
        b"1e9999",
        b"1." + b"0" * 50 + b"1",
        b"9" * 5000,
        b'{"x":0,"x":1}',
        b'{"x":0," x ":1}',
        b"+1",
        b"01",
    ):
        yield "raw_token", raw.replace(b" 1,", b" " + token + b",", 1), False, 0
    for n in range(1, 21):
        rotated = chain[n:-1] + chain[:n] + chain[-1:]
        yield "wrong_chronology", json.dumps(rotated).encode(), True, 0


def check_report(label, report, valid, reward):
    score = report.get("reward")
    if (
        type(score) is not int
        or score != reward
        or report.get("valid_format") is not valid
    ):
        raise AssertionError(
            f"{label} expected {(valid, reward)}, got "
            f"{(report.get('valid_format'), score)}"
        )
    if (report["correct_points"] == 21) != bool(reward):
        raise AssertionError(f"{label} inconsistent bridge diagnostics")


def test_entrypoint(tests, work, answer, key):
    """Exercise the shell wrapper and real output files, including special inputs."""
    log = work / "out"
    env = dict(
        os.environ,
        VLE_PYTHON=sys.executable,
        VLE_WORKSPACE_DIR=str(work),
        VLE_LOG_DIR=str(log),
    )
    labels = []

    def run(label, valid=False, reward=0):
        for filename in ("reward.txt", "report.json"):
            (log / filename).unlink(missing_ok=True)
        subprocess.run(
            ["bash", str(tests / "test.sh")], env=env, cwd=work, timeout=10, check=True
        )
        if (log / "reward.txt").read_text().strip() != str(reward):
            raise AssertionError(f"{label} wrong reward file")
        if (log / "reward.json").exists():
            raise AssertionError(f"{label} unexpected reward.json")
        check_report(
            label, json.loads((log / "report.json").read_bytes()), valid, reward
        )
        labels.append(label)

    run("missing")
    answer.mkdir()
    run("directory")
    answer.rmdir()
    os.mkfifo(answer)
    run("fifo")
    answer.unlink()
    target = work / "target"
    target.write_text(json.dumps(key))
    answer.symlink_to(target)
    run("symlink")
    answer.unlink()
    for label, data in (
        ("empty", b""),
        ("utf8", b"\xff"),
        ("truncated", b"[["),
        ("nan", b"[NaN]"),
        ("duplicate", b'{"q":1,"q":0}'),
        ("deep", b"[" * 2000 + b"]" * 2000),
    ):
        answer.write_bytes(data)
        run(label)
    answer.write_bytes(target.read_bytes())
    run("exact", True, 1)
    answer.write_text(json.dumps([key[1], key[0]] + key[2:]))
    run("wrong_order", True, 0)
    print(f"Wrapper passed {len(labels)} cases ({', '.join(labels)})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_root", type=Path)
    tests = parser.parse_args().task_root.resolve() / "tests"
    key = json.loads((tests / "gt.json").read_bytes())["chain"]
    score = runpy.run_path(str(tests / "evaluate.py"))["score"]
    counts = Counter()
    outcomes = Counter()
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        work = Path(tmp).resolve()
        answer = work / "answer.json"
        test_entrypoint(tests, work, answer, key)
        for group, data, valid, reward in cases(key):
            answer.write_bytes(data)
            counts[group] += 1
            check_report(f"{group} #{counts[group]}", score(key, answer), valid, reward)
            outcomes[(valid, reward)] += 1
    for group in sorted(counts):
        print(group, counts[group])
    print(f"Direct checks passed {sum(counts.values())} cases")
    for (valid, reward), count in sorted(outcomes.items()):
        print(f"valid={valid} reward={reward} count={count}")


if __name__ == "__main__":
    main()
