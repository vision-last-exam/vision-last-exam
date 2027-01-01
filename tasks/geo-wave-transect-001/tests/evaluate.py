"""Offline binary grader. Keep malformed predictions on the normal zero-reward path."""

import json
import sys
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result or key != key.strip():
            raise ValueError("noncanonical key")
        result[key] = value
    return result


def reject(_):
    raise ValueError("nonstandard constant")


def grade(answer, gt):
    if type(answer) is not dict or set(answer) != {"fast_files", "fast", "slow"}:
        raise ValueError
    a = answer["fast_files"]
    if (
        type(a) is not list
        or len(a) != 17
        or any(type(v) is not str or v not in ["a", "b"] for v in a)
    ):
        raise ValueError
    wrong = [j + 1 for j, (v, w) in enumerate(zip(a, gt["fast_files"])) if v != w]
    res = {"stations_correct": 17 - len(wrong), "wrong_stations": wrong}
    good = not wrong
    for key in ["fast", "slow"]:
        x = answer[key]
        if (
            type(x) is not list
            or len(x) != 17
            or any(type(k) not in (int, float) or not 0 <= k <= 3 for k in x)
        ):
            raise ValueError
        err = [abs(v - w) for v, w in zip(x, gt[key])]
        mae = sum(err) / 17
        rmse = (sum(e * e for e in err) / 17) ** 0.5
        res[key + "_mae"] = mae
        res[key + "_rmse"] = rmse
        res[key + "_ok"] = mae <= 0.08 and rmse <= 0.12
        good = good and res[key + "_ok"]
    return dict(reward=int(good), **res)


def main(ws, log):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    report = {"reward": 0, "status": "invalid or missing answer"}
    try:
        prediction = ws / "answer.json"
        if (
            prediction.is_file()
            and not prediction.is_symlink()
            and prediction.stat().st_size <= 65536
        ):
            answer = json.loads(
                prediction.read_text(encoding="utf-8"),
                object_pairs_hook=unique,
                parse_constant=reject,
            )
            report = grade(answer, gt)
    except (
        ValueError,
        OSError,
        TypeError,
        OverflowError,
        RecursionError,
        IndexError,
        KeyError,
    ):
        pass
    log.mkdir(exist_ok=True, parents=True)
    (log / "report.json").write_text(
        json.dumps(report, sort_keys=True) + "\n", encoding="utf-8"
    )
    (log / "reward.txt").write_text(str(report["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
