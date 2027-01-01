"""Check the sealed inputs, recorded answers, and the previous visual answer."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path


def sha256(path):
    raw = path.read_bytes()
    if path.suffix in (".md", ".json", ".py"):
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


here = Path(__file__).resolve().parent
root = here.parent
spec = importlib.util.spec_from_file_location("grader", root / "tests/evaluate.py")
grader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grader)
runs = json.loads((here / "runs.json").read_text(encoding="utf8"))
expected = json.loads((here / "input_hashes.json").read_text(encoding="utf8"))
media = root / "environment/assets"
assert {f.name: sha256(f) for f in media.iterdir() if f.is_file()} == expected
for name, digest in runs["verifier_files"].items():
    assert sha256(root / "tests" / name) == digest
manifest = {"instruction.md": sha256(root / "instruction.md")}
manifest.update({"private/" + k: v for k, v in runs["verifier_files"].items()})
manifest.update({"assets/" + k: v for k, v in expected.items()})
locked = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
for key in ("visual", "prompt"):
    assert runs[key]["manifest_sha256"] == locked
    assert runs[key]["instruction_sha256"] == manifest["instruction.md"]
print("Current prompt, verifier, atlas, target and", len(expected), "images verified")
for kind in ("visual", "prompt", "metadata", "oracle", "previous_head"):
    entry = runs[kind]
    file = here / entry["answer"]
    assert sha256(file) == entry["answer_sha256_lf"]
    reward, result = grader.grade(file)
    target = entry.get("current_score", entry)
    assert reward == target["reward"]
    for k, x in result.items():
        if type(x) is float:
            assert math.isclose(x, target[k], abs_tol=1e-10, rel_tol=0)
        else:
            assert x == target[k]
    if kind in ("visual", "oracle", "previous_head"):
        old = entry.get("original_score", entry.get("original_result"))
        old_ok = (abs(result["length_mm"] - result["optimal_mm"]) <= 4 * .228093852
                  and result["min_clearance_mm"] >= 1 - 2 * .228093852)
        assert int(old_ok) == old["reward"]
    print(kind, reward, json.dumps(result))
