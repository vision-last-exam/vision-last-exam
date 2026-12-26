"""Draft agreement with partial labels. Not a clinical accuracy measurement."""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("duplicate JSON key")
    return dict(pairs)

def read_predictions(path, gt):
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or invalid answer")
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("oversized answer")
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"detections"}:
        raise ValueError("expected only detections")
    runs = data["detections"]
    n = gt["frame_count"]
    if not isinstance(runs, list) or len(runs) > n:
        raise ValueError("invalid run list")
    marks = {}
    prev = -1
    for item in runs:
        if not isinstance(item, list) or len(item) != 4 or any(type(v) is not int for v in item):
            raise ValueError("expected four integers per run")
        a,b,x,y = item
        if not (prev < a <= b < n and 0 <= x < gt["width"] and 0 <= y < gt["height"]):
            raise ValueError("overlap, unsorted runs or out-of-bounds value")
        marks.update((t,(x,y)) for t in range(a,b+1))
        prev = b
    return marks

def distance(p, ref):
    if len(ref) == 1:
        return math.dist(p,ref[0])
    best = math.inf
    for (x,y),(u,v) in zip(ref,ref[1:]):
        dx,dy = u-x,v-y
        t = ((p[0]-x)*dx+(p[1]-y)*dy)/(dx*dx+dy*dy)
        t = max(0,min(1,t))
        best = min(best,math.dist(p,(x+t*dx,y+t*dy)))
    return best

def compare(marks,gt):
    # Keep per-slice weights exact through the inclusive F1 comparison.
    hits = predicted = Fraction(0)
    positives = 0
    evidence = []
    unmarked = []
    for r in gt["planes"]:
        if r["basis"] == "boundary":
            continue
        n = r["last"]-r["first"]+1
        points = [marks[t] for t in range(r["first"],r["last"]+1) if t in marks]
        if r["basis"] == "unmarked":
            if points:
                unmarked.append(r["slice"])
            continue
        predicted += Fraction(len(points), n)
        positives += 1
        correct = sum(distance(p,r["points"]) <= r["radius_px"] for p in points)
        hits += Fraction(correct, n)
        if r["basis"] == "lecture":
            evidence.append(correct > 0)
    f1 = 2*hits/(predicted+positives) if positives else Fraction(0)
    threshold = Fraction(str(gt["provisional_min_f1"]))
    passed = bool(evidence) and all(evidence) and f1 >= threshold
    return dict(reward=int(passed), draft_f1=float(f1), educator_hits=sum(evidence),
                educator_total=len(evidence), unmarked_slices_for_review=unmarked,
                requires_expert_review=True, label_status=gt["status"])

def main():
    parser=argparse.ArgumentParser()
    for key in ("gt","pred","report","reward"):
        parser.add_argument("--"+key,type=Path,required=True)
    a=parser.parse_args()
    gt=json.loads(a.gt.read_text(encoding="utf-8"))
    try:
        result=compare(read_predictions(a.pred,gt),gt)
    except (ValueError,OSError,RecursionError) as exc:
        result=dict(reward=0,error=str(exc)[:160],requires_expert_review=True)
    a.report.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    a.reward.write_text(str(result["reward"])+"\n",encoding="ascii")

if __name__ == "__main__":
    main()
