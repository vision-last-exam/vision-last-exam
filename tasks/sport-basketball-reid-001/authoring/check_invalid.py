from pathlib import Path
import subprocess as sp, sys, json, tempfile

t = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    for raw in [
        "[" * 5000 + "]" * 5000,
        '{"a":' * 5000 + "1" + "}" * 5000,
        '{"a":1,"a":2}',
        None,

    ]:
        for key in ("pred", "reward", "report"):
            (d / key).unlink(missing_ok=True)
        if raw is not None:
            (d / "pred").write_text(raw)
        sp.run(
            [
                sys.executable,
                t / "tests/evaluate.py",
                "--gt",
                t / "tests/gt.json",
                "--pred",
                d / "pred",
                "--report",
                d / "report",
                "--reward",
                d / "reward",
            ],
            check=True,
        )
        report = json.loads((d / "report").read_bytes())
        expected = 0
        assert int((d / "reward").read_text()) == expected == int(report["passed"])
