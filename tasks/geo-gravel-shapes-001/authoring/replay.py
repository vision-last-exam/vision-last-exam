"""Replay only this revision's saved answers with the actual offline verifier."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVIDENCE = HERE / "astra-xhigh"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(raw):
    with tempfile.TemporaryDirectory() as tmp:
        answer = Path(tmp) / "answer.json"
        if raw is not None:
            answer.write_bytes(raw)
        subprocess.run([sys.executable, "-B", str(ROOT / "tests/evaluate.py"),
                        str(answer), tmp], check=True)
        report = read(Path(tmp) / "report.json")
        assert report["reward"] == int((Path(tmp) / "reward.txt").read_text())
        return report


def main():
    manifest = read(EVIDENCE / "tested-files.json")
    for name, expected in manifest["files"].items():
        raw_bytes = (ROOT / name).read_bytes()
        if name == "task.toml" and hashlib.sha256(raw_bytes).hexdigest() != expected:
            # PR #139 reviewer requested a metadata-only capability correction.
            # Check the exact reverse edit against the original frozen hash;
            # all other bytes and historical run identities must remain unchanged.
            before = b'capability="III. Super-Decoding"\n'
            after = b'capability="II. Hyper-Capacity"\n'
            assert raw_bytes.count(after) == 1 and before not in raw_bytes, name
            raw_bytes = raw_bytes.replace(after, before, 1)
            print("Capability metadata corrected; validating against the original frozen task.toml.")
        assert hashlib.sha256(raw_bytes).hexdigest() == expected, name
    raw = (ROOT / "tests/gt.json").read_bytes()
    assert score(raw)["reward"] == 1
    for value in (None, b"", b"null", b"{", b"[]", b"NaN", b"Infinity", b"1e999",
                  b'{"A":1,"A":2}', b'{"A":[]," A ":[]}'):
        assert score(value)["reward"] == 0
    sessions = set()
    for k in range(1, 4):
        folder = EVIDENCE / str(k)
        run = read(folder / "run.json")
        assert run["trial"] == k
        assert run["model"] == "gpt-6.3-astra" and run["effort"] == "xhigh"
        assert not run["web_search"] and not run["docker_networks"]
        assert run["agent_exit_code"] == 0 and run["exception_info"] is None
        assert run["instruction_sha256"] == digest(ROOT / "instruction.md")
        assert run["harbor_task_checksum"] == manifest["harbor_task_checksum"]
        assert run["harbor_lock_digest"] == manifest["harbor_lock_digest"]
        assert run["answer_sha256"] == digest(folder / "answer.json")
        assert run["report_sha256"] == digest(folder / "report.json")
        sessions.add(run["session_fingerprint"])
        report = score((folder / "answer.json").read_bytes())
        assert report == read(folder / "report.json")
        assert report["reward"] == run["reward"] == int((folder / "reward.txt").read_text())
        print(k, report, read(folder / "metrics.json")["summary"])
    assert len(sessions) == 3


if __name__ == "__main__":
    main()
