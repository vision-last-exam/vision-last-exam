"""Exercise the public answer contract and every individual word position."""
from copy import deepcopy
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK/"tests"))
from evaluate import CLIPS, PANELS, MAX_BYTES, evaluate

GT = TASK/"tests/gt.json"
truth = json.loads(GT.read_text())


def main():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"answer.json"
        log = Path(tmp)/"report.json"
        score = Path(tmp)/"reward.txt"

        invalid = {"reward": 0, "continuous_score": 0.0, "valid": False}

        def expect(value, reward, *, cli=False):
            data = value if isinstance(value, bytes) else json.dumps(value).encode()
            path.write_bytes(data)
            report = evaluate(path, GT)
            assert type(report["reward"]) is int and report["reward"] == reward, report
            assert type(report["continuous_score"]) is float
            if report["valid"]:
                assert report["continuous_score"] == report["correct_panels"] / 40
                assert (report["continuous_score"] == 1.0) == bool(reward)
            else:
                assert report == invalid
            if cli:
                subprocess.run([sys.executable, "-I", "-B", str(TASK/"tests/evaluate.py"),
                                "--gt", str(GT), "--pred", str(path),
                                "--report", str(log), "--reward", str(score)],
                               check=True, stdout=subprocess.DEVNULL)
                assert int(score.read_text()) == reward and json.loads(log.read_text()) == report
            return report

        assert evaluate(path, GT) == invalid
        perfect = expect(truth, 1, cli=True)
        assert perfect["correct_words"] == 240 and perfect["continuous_score"] == 1.0
        # Cover all lower scores with distinct, well-formed but incorrect sentences.
        copy = deepcopy(truth)
        for i, (c, p) in enumerate(product(CLIPS, PANELS), 1):
            copy[c][p] = "wrong" + p.lower() + " " + copy[c][p].split(" ", 1)[1]
            result = expect(copy, 0, cli=(i == 1))
            assert result["valid"] and result["continuous_score"] == (40 - i) / 40
        normalized = {k: {p: "\t  ".join(v.upper().split())+"!。" for p,v in reversed(row.items())}
                      for k,row in reversed(truth.items())}
        expect(normalized, 1)
        expect(GT.read_bytes().ljust(MAX_BYTES, b" "), 1)
        for c in CLIPS:
            copy = deepcopy(truth)
            del copy[c]
            assert expect(copy, 0) == invalid
            for p in PANELS:
                copy = deepcopy(truth)
                del copy[c][p]
                assert expect(copy, 0) == invalid
                for j in range(6):
                    copy = deepcopy(truth)
                    words = copy[c][p].split()
                    words[j] = "wrong"
                    copy[c][p] = " ".join(words)
                    r = expect(copy, 0)
                    assert (r["correct_words"], r["correct_panels"], r["correct_clips"]) == (239,39,9)
                    assert r["continuous_score"] == 0.975
            for a,b in combinations(PANELS,2):
                copy = deepcopy(truth)
                copy[c][a], copy[c][b] = copy[c][b], copy[c][a]
                assert expect(copy, 0)["continuous_score"] == 0.95
        for a,b in combinations(CLIPS,2):
            copy = deepcopy(truth)
            copy[a], copy[b] = copy[b], copy[a]
            assert expect(copy, 0)["continuous_score"] == 0.8
        for v in (None, False, [], 1, {}, "a b c d 2 f", "a b c d é f", "one two", truth["clip01"]["BR"]):
            obj = deepcopy(truth)
            obj["clip01"]["TL"] = v
            assert expect(obj, 0) == invalid
        for key in (" TL", "TL ", "tl", "other"):
            obj = deepcopy(truth)
            obj["clip01"][key] = obj["clip01"]["TL"]
            assert expect(obj, 0) == invalid
        valid = json.dumps(truth).encode()
        dup = b'{"clip01":{},'+valid[1:]
        inner = valid.replace(b'"TL":', b'"TL":"x","TL":', 1)
        for sample in (b"", b"\xff", b"\xef\xbb\xbf"+valid, dup, inner, b"[]", b"NaN", b"null",
                       b"["*4100+b"]"*4100, b"0"*10000, valid+b"{}",
                       b'{" clip01":{},'+valid[1:], valid.ljust(MAX_BYTES+1,b" ")):
            assert expect(sample, 0, cli=True) == invalid
        path.unlink()
        path.symlink_to(GT)
        assert evaluate(path, GT) == invalid
        print("Passed all 41 diagnostic scores, 240 single-word errors, 60 panel swaps, "
              "45 clip swaps and schema checks.")


if __name__ == "__main__":
    main()
