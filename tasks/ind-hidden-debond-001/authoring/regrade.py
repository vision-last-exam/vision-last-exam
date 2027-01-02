"""Verify trial inputs and replay the submitted answers with this task's grader."""
import hashlib
import importlib.util
import json
from pathlib import Path


def sha256(path):
    raw = path.read_bytes()
    if path.suffix in ('.md', '.json', '.py'):
        raw = raw.replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()


here = Path(__file__).resolve().parent
root = here.parent
spec = importlib.util.spec_from_file_location("grader", root / "tests" / "evaluate.py")
grader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grader)
runs = json.loads((here / "runs.json").read_text(encoding="utf8"))
expected = json.loads((here / "input_hashes.json").read_text(encoding="utf8"))
media = root / "environment" / "assets"
assert {f.name: sha256(f) for f in media.iterdir() if f.is_file()} == expected
prompt = root / "instruction.md"
assert sha256(prompt) == runs["prompt"]["instruction_sha256"]
visual_text = prompt.read_text(encoding='utf8').encode('utf8')
change = runs.get("revision_notes", {}).get("wording")
if change:
    visual_text = visual_text.replace(change["after"].encode(), change["before"].encode())
assert hashlib.sha256(visual_text).hexdigest() == runs["visual"]["instruction_sha256"]
print("Verified both prompts and", len(expected), "input images")
for kind in ("visual", "prompt", "metadata", "oracle", "isolated_high", "isolated_xhigh"):
    f = here / (kind + ".json")
    assert sha256(f) == runs[kind]["answer_sha256_lf"]
    reward, result = grader.grade(f)
    assert reward == runs[kind]["reward"]
    assert abs(result["radial_error_mm"] - runs[kind]["radial_error_mm"]) < 1e-9
    if kind.startswith("isolated_"):
        rec = runs[kind]
        assert rec["instruction_sha256"] == sha256(prompt)
        assert rec["verifier_sha256"] == sha256(root / "tests" / "evaluate.py")
        assert rec["key_sha256"] == sha256(root / "tests" / "gt.json")
        assert rec["first_command_stdout"] == "ISOLATION 1 10013"
        assert rec["web_search"] == 0 and "sandbox_workspace_write.network_access=false" in rec["flags"]
        assert rec["input_count"] == len(expected) + 1
        assert abs(result["radial_error_mm"] - 25 - rec["signed_excess_mm"]) < 1e-9
    print(kind, reward, json.dumps(result, ensure_ascii=False))
