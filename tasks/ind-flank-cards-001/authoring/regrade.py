"""Reproduce overlap counts, nonvisual baselines and the archived assignments."""
from pathlib import Path
from itertools import combinations
import hashlib
import importlib.util
import json
import math
import tempfile

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK / "environment" / "assets"


def read(f):
    return json.loads(f.read_text(encoding="utf-8"))


def digest(f):
    content = f.read_bytes()
    if f.suffix in (".md", ".json", ".py"):
        content = content.replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def cycles(pred, truth):
    if set(pred) != set(truth) or sorted(pred.values()) != sorted(truth.values()):
        return []
    reverse = {card: k for k, card in truth.items()}
    edges = {k: reverse[v] for k, v in pred.items() if truth[k] != v}
    output = []
    while edges:
        first = key = min(edges)
        path = []
        while key in edges:
            path.append(key)
            key = edges.pop(key)
        assert key == first
        output.append(path)
    return output


def overlap(data):
    cards = data["cards"]
    adj = {k: set() for k in cards}
    for a, b in combinations(cards, 2):
        x, y = cards[a], cards[b]
        if abs(x[0] - y[0]) < 20 and abs(x[1] - y[1]) < 17:
            adj[a].add(b)
            adj[b].add(a)
    queue = [min(cards)]
    seen = set()
    while queue:
        k = queue.pop()
        if k not in seen:
            seen.add(k)
            queue.extend(adj[k] - seen)
    print("Old rule would separate", sum(map(len, adj.values())) // 2, "of",
          math.comb(len(cards), 2), "pairs. Connected component size", len(seen))
    assert seen == set(cards)


def replay():
    spec = importlib.util.spec_from_file_location("grader", TASK / "tests" / "evaluate.py")
    grader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grader)
    truth = read(TASK / "tests" / "gt.json")
    manifest = {"instruction.md": digest(TASK / "instruction.md")}
    manifest.update({f.relative_to(ASSETS).as_posix(): digest(f)
                     for f in ASSETS.rglob("*") if f.is_file()})
    assert manifest == read(HERE / "manifest.json")
    data = read(ASSETS / "inspection.json")
    overlap(data)
    runs = read(HERE / "runs.json")
    records = read(HERE / "source.json")["records"]
    for key in ["high", "xhigh", "prompt", "metadata"]:
        item = runs[key]
        f = HERE / item["answer"]
        assert digest(f) == item["answer_sha256_lf"]
        assert item["instruction_sha256"] == manifest["instruction.md"]
        assert digest(TASK / "tests" / "evaluate.py") == item["verifier_sha256"]
        assert digest(TASK / "tests" / "gt.json") == item["key_sha256"]
        assert item["first_command_stdout"] == "ISOLATION 1 10013"
        assert item["web_search"] == 0 and "sandbox_workspace_write.network_access=false" in item["flags"]
        result, detail = grader.grade(f)
        assert item["reward"] == result
        assert all(item.get(k) == v for k, v in detail.items())
        paths = cycles(read(f), truth)
        assert paths == item["assignment_cycles"]
        print(key, result, detail, paths)
        if key in ("high", "xhigh"):
            print("Former trays", [[records[x]["former_tray"] for x in path] for path in paths])

    ids = sorted(data["specimens"])
    cards = sorted(data["cards"])
    controls = {"numeric ID order": dict(zip(ids, cards))}
    for feature in ("scale", "bytes"):
        def get(k):
            if feature == "scale":
                return data["specimens"][k]
            return (ASSETS / "specimens" / (k + ".jpg")).stat().st_size
        for idx in range(3):
            for flip in (False, True):
                order = sorted(cards, key=lambda k: data["cards"][k][idx], reverse=flip)
                controls[feature, idx, flip] = dict(zip(sorted(ids, key=get), order))
    with tempfile.TemporaryDirectory() as temp:
        answer = Path(temp) / "answer.json"
        hits = []
        for tag, control in controls.items():
            answer.write_text(json.dumps(control), encoding="utf-8")
            result, detail = grader.grade(answer)
            assert not result
            hits.append(detail["correct"])
        print("ID control", hits[0], "of 21. Best of", len(hits), "valid metadata controls", max(hits))


if __name__ == "__main__":
    replay()
