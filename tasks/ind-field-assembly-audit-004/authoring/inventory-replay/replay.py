"""Audit the two recorded inventory sequences and the archived xhigh answer."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
UNITS = set("ABCDEFGHJKL")
NEEDS = dict(A="J", B="G", C="H", D="B", E="L", H="K", J="F", K="A", L="C")


def pack(parts):
    return "".join(sorted(parts)) or "-"


def audit(states):
    rows = {}
    changed = absent = new_count = same_job = 0
    for cell, sequence in states.items():
        if len(sequence) != 31 or any(len(s) != 7 or not s <= UNITS for s in sequence):
            raise ValueError("Invalid inventory")
        ledger, alternative, history = set(), set(), []
        for i, (before, after) in enumerate(zip(sequence, sequence[1:]), 1):
            removed, fitted = before - after, after - before
            if not 1 <= len(fitted) <= 3:
                raise ValueError("Invalid job size")
            bad = {p for p in fitted if p in NEEDS and NEEDS[p] not in after}
            ledger = (ledger - fitted) | bad
            alternative = ((alternative - fitted) | bad) & after
            rows[f"{cell}{i}"] = list(map(pack, (removed, fitted, bad, ledger)))
            history.append((bad, fitted - bad))
            changed += ledger != alternative
            absent += len(ledger - after)
            new_count += len(bad)
            same_job += sum(NEEDS[p] in removed for p in bad)
        first = next(i for i, (bad, _) in enumerate(history, 1) if bad)
        parts = history[first - 1][0]
        repairs = [next((str(i) for i, (_, legal) in enumerate(history, 1)
                         if i > first and p in legal), "0") for p in sorted(parts)]
        rows[cell] = [str(first), pack(parts), ",".join(repairs), pack(UNITS - sequence[-1])]
    return rows, dict(changed_ledgers_if_cleared_on_removal=changed,
                      absent_open_part_step_pairs=absent, new_violations=new_count,
                      prerequisite_removed_in_same_job=same_job)


def differences(reference, other):
    result = dict(transition=[], ledger_only=[], other_job=[], summary=[])
    for key, row in reference.items():
        alt = other[key]
        if row == alt:
            continue
        if len(key) == 1:
            result["summary"].append(key)
        elif row[:2] != alt[:2]:
            result["transition"].append(key)
        elif row[2] == alt[2]:
            result["ledger_only"].append(key)
        else:
            result["other_job"].append(key)
    return result


def replay():
    events = json.loads((HERE.parent / "events.json").read_text())
    states = {cell: [set(e["parts"]) for e in events[cell]] for cell in "XY"}
    rows, counts = audit(states)
    if rows != json.loads((ROOT / "tests/gt.json").read_text())["rows"]:
        raise ValueError("Recorded states do not reproduce the key")
    lines = (HERE.parent / "astra-xhigh/answer.txt").read_text().splitlines()
    answer = {key: fields for key, *fields in (line.split() for line in lines if line.strip())}
    if len([s for s in lines if s.strip()]) != len(rows) or answer.keys() != rows.keys():
        raise ValueError("Missing or duplicate rows")

    # Start from step 00. Only the two transition fields enter reconstruction.
    inferred, changes = {}, {}
    for cell, sequence in states.items():
        inferred[cell] = [sequence[0]]
        for i, recorded in enumerate(sequence[1:], 1):
            key = f"{cell}{i}"
            removed, fitted = map(set, answer[key][:2])
            last = inferred[cell][-1]
            if not removed <= last or fitted & last:
                raise ValueError(f"Inconsistent transition at {key}")
            current = (last - removed) | fitted
            inferred[cell].append(current)
            if current != recorded:
                single = {c: seq.copy() for c, seq in states.items()}
                single[cell][i] = current
                changes[key] = dict(replace=pack(recorded - current), with_parts=pack(current - recorded),
                                    **differences(rows, audit(single)[0]))
    if audit(inferred)[0] != answer:
        raise ValueError("Reconstruction differs from the archived answer")
    return dict(verified_key_rows=len(rows), reconstructed_answer_rows=len(answer),
                matching_answer_rows=sum(rows[k] == answer[k] for k in rows),
                matching_post_job_states=sum(len(s) - 1 for s in states.values()) - len(changes),
                isolated_changes=changes, mismatches=differences(rows, answer),
                history_example={f"X{i}": [pack(states["X"][i]), rows[f"X{i}"][3]]
                                 for i in (2, 27)}, **counts)


if __name__ == "__main__":
    report = replay()
    print(json.dumps(report, indent=2))
    if report != json.loads((HERE / "expected.json").read_text()):
        raise SystemExit("Replay differs from expected.json")
