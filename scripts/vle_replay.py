"""Compare VLE verifiers on identical answer bytes. Use trusted checkouts only."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

from vle_cases import cases
from vle_timeline import steps


class CheckError(Exception):
    """A run that could not produce a trustworthy binary judgement."""


def read(path, limit=16 << 20):
    if not path.is_file() or path.is_symlink():
        raise CheckError(f"missing or invalid {path.name}")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise CheckError(f"oversized {path.name}")
    return raw


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def task_dir(repo, name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name):
        raise CheckError("invalid task ID")
    path = (repo / "tasks" / name).resolve()
    if path.parent != (repo / "tasks").resolve() or not (path / "tests/test.sh").is_file():
        raise CheckError("task or verifier missing")
    return path


def fingerprint(task):
    # Includes test.sh, evaluate.py, labels and reference masks, even for a dirty tree.
    files = []
    for path in sorted((task / "tests").rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            with path.open("rb") as f:
                files.append((path.relative_to(task).as_posix(), hashlib.file_digest(f, "sha256").hexdigest()))
    return digest(json.dumps(files).encode())


def execute(task, script, root, timeout):
    workspace, logs = root / "workspace", root / "logs"
    workspace.mkdir(exist_ok=True)
    logs.mkdir()
    # Avoid passing unrelated credentials or shell startup hooks to the task.
    env = {k: os.environ[k] for k in ("PATH", "PYTHONPATH", "LANG", "LC_ALL") if k in os.environ}
    env.update(HOME=str(root), TMPDIR=str(root), VLE_WORKSPACE_DIR=str(workspace), VLE_LOG_DIR=str(logs),
               VLE_PRED_FILE=str(workspace / "answer.json"), VLE_PYTHON=sys.executable,
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    # No shell interpolation, no recorded commands, no raw predictions in the log.
    with subprocess.Popen(["bash", task / script], env=env, cwd=root, start_new_session=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL) as process:
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise CheckError(f"{script} timed out") from None
    if code:
        raise CheckError(f"{script} exited {code}")


def oracle(task, timeout):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        execute(task, "solution/solve.sh", root, timeout)
        return read(root / "workspace/answer.json")


def binary(raw):
    value = raw.strip()
    if not re.fullmatch(rb"[01](?:\.0+)?", value):
        raise CheckError("invalid binary reward")
    return int(value[:1])


def invalid_constant(_):
    raise CheckError("non-finite JSON constant")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise CheckError("duplicate key in oracle or diagnostics")
    return obj


def obj(raw, *, parse_float=float):
    result = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant,
                        parse_float=parse_float)
    if not isinstance(result, dict):
        raise CheckError("expected JSON object in oracle or diagnostics")
    return result


def attachments(paths):
    files = {}
    remaining = 64 << 20
    for path in paths:
        if (not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", path.name)
                or path.name.lower() in {"answer.json", *(n.lower() for n in files)}):
            raise CheckError("invalid or duplicate asset name")
        data = read(path, remaining)
        remaining -= len(data)
        files[path.name] = data
    return files


def grade(task, raw, timeout, assets=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if raw is not None:
            (root / "workspace").mkdir()
            (root / "workspace/answer.json").write_bytes(raw)
            for name, data in (assets or {}).items():
                (root / "workspace" / name).write_bytes(data)
        execute(task, "tests/test.sh", root, timeout)
        score = binary(read(root / "logs/reward.txt", 64))
        report = obj(read(root / "logs/report.json"), parse_float=Decimal)
        if "reward" in report and (type(report["reward"]) not in (int, Decimal)
                                   or report["reward"] != score):
            raise CheckError("report.json disagrees with reward.txt")
        return score


def reverse_objects(raw):
    # Preserve numeric tokens such as 0.1000000000000000001 during permutation.
    class Token(str):
        pass

    def emit(value):
        if isinstance(value, Token):
            return str(value)
        if isinstance(value, dict):
            members = (json.dumps(k) + ":" + emit(v) for k, v in reversed(value.items()))
            return "{" + ",".join(members) + "}"
        if isinstance(value, list):
            return "[" + ",".join(map(emit, value)) + "]"
        return json.dumps(value, allow_nan=False)

    return emit(json.loads(raw, parse_float=Token, parse_int=Token, object_pairs_hook=unique,
                           parse_constant=invalid_constant)).encode()


def probes(task, timeout, common_only=False):
    raw = oracle(task, timeout)
    answer = obj(raw)
    yield "oracle", raw, 1
    # Permute object members only. The order of list entries may be meaningful.
    yield "reordered", reverse_objects(raw), 1
    yield "missing", None, 0
    yield "array-root", b"[]", 0
    yield "malformed", b'{"bad":', 0
    if not common_only:
        yield from cases(task, answer)


def trial(source, trajectory, task, run, model, show):
    """Read only the answer, reward and timeline. Never inspect the action text for answers."""
    meta = {}
    if source.is_dir():
        def select(names):
            found = [source / p for p in names if (source / p).exists()]
            if len(found) > 1:
                raise CheckError("ambiguous trial layout, supply explicit files")
            if found and not found[0].resolve().is_relative_to(source.resolve()):
                raise CheckError("trial artifact resolves outside its directory")
            return found[0] if found else None

        answer = select(["artifacts/answer.json", "answer.json"])
        reward = select(["verifier/reward.txt", "reward.txt"])
        trajectory = trajectory or select(["agent/trajectory.json", "trajectory.json"])
        if not answer:
            raise CheckError("missing answer artifact")
        if reward:
            # Historical scores can be wrong. Only an explicit expectation is a test.
            meta["recorded_reward"] = binary(read(reward, 64))
    else:
        answer = source
    if trajectory:
        if trajectory.is_symlink() or not trajectory.is_file():
            raise CheckError("invalid trajectory file")
        timeline = steps(trajectory, task, run, model)
        meta["step_count"] = len(timeline)
        if show:
            meta["steps"] = timeline
    elif show or run is not None or model is not None:
        raise CheckError("a trajectory is required")
    return read(answer), meta


def reason(exc):
    if isinstance(exc, CheckError):
        return str(exc)
    # A parser message, file path or exception argument could include a submitted value.
    return type(exc).__name__


def check_task(name, args):
    record = {"task": name, "cases": []}
    try:
        current = task_dir(args.repo, name)
        before = task_dir(args.baseline, name) if args.baseline else None
        targets = {"current": current}
        if before:
            targets["baseline"] = before
        record["verifiers"] = {k: fingerprint(v) for k, v in targets.items()}
        assets = {}
        if args.mode == "check":
            source = before or current
            record["solution_sha256"] = digest(read(source / "solution/solve.sh"))
            inputs = probes(source, args.timeout, args.common_only)
        else:
            raw, info = trial(args.source, args.trajectory, name, args.run, args.model, args.show_steps)
            assets = attachments(args.assets)
            if assets:
                record["asset_sha256"] = {k: digest(v) for k, v in assets.items()}
            record.update(info)
            inputs = [("submission", raw, args.expected)]
        seen = set()
        for label, raw, expected in inputs:
            if label in seen:
                raise CheckError("duplicate case name")
            seen.add(label)
            row = {"case": label, "expected": expected,
                   "answer_sha256": digest(raw) if raw is not None else None}
            record["cases"].append(row)
            for role, directory in targets.items():
                try:
                    row[role] = grade(directory, raw, args.timeout, assets)
                except (CheckError, OSError, ValueError, ArithmeticError, RecursionError) as error:
                    row.setdefault("errors", {})[role] = reason(error)
            row["status"] = classify(row)
    except (CheckError, OSError, ValueError, TypeError, KeyError, IndexError,
            ArithmeticError, RecursionError, RuntimeError) as error:
        record["error"] = reason(error)
    return record


def classify(row):
    if row.get("errors"):
        return "error"
    target = row["expected"]
    changed = "baseline" in row and row["current"] != row["baseline"]
    if target is None:
        return "changed" if changed else "observed"
    if row["current"] != target:
        return "regression" if changed else "mismatch"
    return "fixed" if changed else "pass"


def batch_jobs(args):
    """A data-only manifest. Never select a checkout or command from it."""
    data = obj(read(args.manifest))
    rows = data.get("trials")
    if set(data) != {"trials"} or not isinstance(rows, list) or not rows:
        raise CheckError("expected a non-empty trials list")
    root = args.manifest.resolve().parent
    ids = set()

    def local(name):
        if not isinstance(name, str) or not name or Path(name).is_absolute():
            raise CheckError("expected a relative artifact path")
        path = root / name
        if not path.resolve().is_relative_to(root) or path.is_symlink():
            raise CheckError("artifact path outside manifest directory or symlink")
        return path

    for item in rows:
        required = {"id", "task", "source"}
        optional = {"assets", "trajectory", "run", "model", "expected"}
        if (not isinstance(item, dict) or not required <= item.keys()
                or item.keys() - required - optional):
            raise CheckError("invalid trial fields")
        ident = item["id"]
        if (not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", ident)
                or ident in ids or not isinstance(item["task"], str)):
            raise CheckError("a trial needs a unique ID and a task name")
        ids.add(ident)
        job = argparse.Namespace(**vars(args))
        job.source = local(item["source"])
        job.expected = item.get("expected")
        if "expected" in item and (type(job.expected) is not int or job.expected not in (0, 1)):
            raise CheckError("expected must be 0 or 1")
        if not isinstance(item.get("assets", []), list):
            raise CheckError("assets must be a list of relative paths")
        job.assets = [local(name) for name in item.get("assets", [])]
        job.trajectory = local(item["trajectory"]) if "trajectory" in item else None
        for key in ("model", "run"):
            if key in item and (not isinstance(item[key], str) or not item[key].strip()):
                raise CheckError(f"{key} must be a non-empty string")
        job.model = item.get("model")
        job.run = item.get("run")
        yield ident, item["task"], job


def run_job(job):
    ident, name, args = job
    result = check_task(name, args)
    if ident is not None:
        result["id"] = ident
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, default=Path.cwd(), help="trusted candidate checkout")
    p.add_argument("--baseline", type=Path, help="optional trusted checkout for side-by-side grading")
    p.add_argument("--output", type=Path, help="write a new JSON file instead of stdout")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--timeout", type=float, default=60, help="seconds per shell invocation")
    commands = p.add_subparsers(dest="mode", required=True)
    check = commands.add_parser("check", help="generate regression probes from the baseline oracles")
    check.add_argument("--common-only", action="store_true", help="omit task-specific regressions")
    check.add_argument("tasks", nargs="*", help="default: registered v0.1 task IDs")
    replay = commands.add_parser("replay", help="rescore a raw answer file or a trial directory")
    replay.add_argument("task")
    replay.add_argument("source", type=Path)
    replay.add_argument("--expected", choices=[0, 1], type=int)
    replay.add_argument("--trajectory", type=Path)
    replay.add_argument("--model")
    replay.add_argument("--run")
    replay.add_argument("--asset", type=Path, action="append", dest="assets", default=[],
                        help="additional file copied by basename, repeat for multiple masks")
    replay.add_argument("--show-steps", action="store_true", help="include potentially private step text")
    batch = commands.add_parser("batch", help="replay trials listed in a local JSON manifest")
    batch.add_argument("manifest", type=Path)
    batch.add_argument("--show-steps", action="store_true", help="include potentially private step text")
    args = p.parse_args(argv)
    if args.jobs < 1 or not (0 < args.timeout < math.inf):
        p.error("jobs and timeout must be positive and finite")
    if args.output and args.output.exists():
        p.error("output already exists")
    if args.mode == "check":
        names = args.tasks
        if not names:
            try:
                registry = obj(read((args.baseline or args.repo) / "registry.json"))
                tasks = registry["releases"]["v0.1"]["tasks"]
                if not isinstance(tasks, dict) or not tasks:
                    raise CheckError("empty or invalid registry")
                names = sorted(tasks)
            except (CheckError, OSError, ValueError, KeyError, TypeError) as error:
                p.error("cannot load v0.1 registry: " + reason(error))
        jobs = [(None, n, args) for n in dict.fromkeys(names)]
    elif args.mode == "batch":
        try:
            jobs = list(batch_jobs(args))
        except (CheckError, OSError, ValueError, RecursionError, RuntimeError) as error:
            p.error("invalid batch: " + reason(error))
    else:
        jobs = [(None, args.task, args)]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(run_job, jobs))
    counts = Counter(row["status"] for result in results for row in result["cases"])
    failures = sum("error" in result for result in results)
    summary = {"tasks": len({r["task"] for r in results}), "runs": len(results),
               "cases": sum(counts.values()), "task_errors": failures, "outcomes": dict(counts)}
    payload = {"schema": 1, "mode": args.mode, "summary": summary, "tasks": results}
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            f.write("\n")
    else:
        print(json.dumps(payload, indent=2))
    print(json.dumps(summary), file=sys.stderr)
    if failures or counts["error"]:
        return 2
    return int(bool(counts["mismatch"] or counts["regression"] or counts["changed"]))


if __name__ == "__main__":
    sys.exit(main())
