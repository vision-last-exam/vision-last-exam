"""Compute the full pair index from the worked readings in image order."""

import sys, json
from itertools import combinations
from pathlib import Path
from PIL import Image

READINGS = """
OPUQEMTRVAFBGCG OPUQMTV KDOPUQEMTRVIB KLDOPUQEMRVWFBJCG
KOUQMTVSNWBCG DPUQEMTRVWHAFBJG KLOPUQMTRVFC KLOPUEMTRVSIJG
KLOUEMTVHABC PUQMTRNHBAC KOUQMTVWHIBJG KLOPUQEMVAFBJ
KOPQEMTVWAF LDOUQEMRVNBC KLOUQEMVABJCG KLOPUEMTRVSNWHF
OUQEVAJB DUEMTRSHI DUQEMTRWHJC UMTRSNHJC
OUTRVAJ UEMTHAJC DOUETVSNWAB DOUQMTRVSWHBG
LOUQTVSNWHIBG LDOPUQEMTRVSWIAG LDOPUQEMTRVA KLDOPQETRVSIFAJBC
KLDOPQEMTRVFBC DOUEVNAFBCG KLDOPUEMTSABJCG KLDOUQTRVSF
KLDPUQEMTRVSFBCG KLDPUQEMTRVNIAFBCG KPUQEM LDOMTVSNAFC
KLDOUMRVSNFJCG KLOPUQEMTVBJGC LDOUMTVSFBCG KPQMTVIFBJ
KLOPEMTRVIAFG KDOUQEMTVSAFBJCG 
""".split()


def solve(book):
    both = []
    for a, b in combinations("ABCDEFGHIJKLMNOPQRSTUVW", 2):
        x, y = [], []
        for n, roll in enumerate(book, 1):
            i, j = roll.rfind(a), roll.rfind(b)
            if min(i, j) < 0:
                continue
            (x if i < j else y).append(n)
        if min(len(x), len(y)) == 0 or len(x) == len(y):
            continue
        if len(x) > len(y):
            both.append([a, b, len(x), y])
        else:
            both.append([b, a, len(y), x])
    return {"changes": sorted(both)}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    assert len(READINGS) == 42
    for j in range(1, 43):
        with Image.open(root / f"R{j:02}.webp") as im:
            im.verify()
    result = json.dumps(solve(READINGS))
    print(result)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(result + "\n")
