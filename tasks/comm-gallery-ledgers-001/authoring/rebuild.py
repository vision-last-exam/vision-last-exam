"""Optional online archival retrieval. Never used during the trial."""
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "authoring"
OUT = Path(sys.argv[1]).resolve()
assert OUT != (ROOT / "environment/assets")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://rosettaapp.getty.edu/delivery/DeliveryManagerServlet?dps_pid=FL"
CSV = ("https://raw.githubusercontent.com/thegetty/provenance-index-csv/"
       "02e1015b6434350b11747ebd8c4e856ce553cf22/knoedler/knoedler.csv")
REF = ['PI Record No.', 'Knoedler Number', 'Page Number', 'Row Number',
       'Artist Name 1', 'Sale Date-Year', 'Sale Date-Month', 'Sale Date-Day',
       'Price Amount', 'Folio', 'Transaction']


def fetch(k, name):
    path = OUT / name
    if not path.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "900",
                        BASE + str(k) + "&dps_func=stream", "-o", path], check=True)
    return path


def photos():
    pdf = fetch(796684, "doc63.pdf").read_bytes()
    assert hashlib.sha256(pdf).hexdigest() == (
        "f6cdcfaa9130c7bce77cb686580305bfdb8d1a9c4fbcb42d8a7f7f384a8bf82f")
    # This particular PDF stores each page as one self-contained JPEG.
    starts = [m.start() for m in re.finditer(b"\xff\xd8\xff", pdf)]
    assert len(starts) == 382
    for page in range(144, 204):
        start = starts[page+54]
        end = pdf.index(b"\xff\xd9", start)+2
        (OUT / f"sales_{page}.jpg").write_bytes(pdf[start:end])
    for page in range(1, 21):
        raw = fetch(4157702+page, f"B3-{31+page}")
        with Image.open(raw) as im:
            im.save(OUT / f"stock_{page:02}.webp", quality=86, method=5)
    for line in (ROOT / "solution/media.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((OUT / name).read_bytes()).hexdigest() == digest, name
    print("All 80 picture digests agree")


def reference():
    rows = []
    proc = subprocess.Popen(["curl", "-fsSL", "--max-time", "180", CSV], stdout=subprocess.PIPE)
    with io.TextIOWrapper(proc.stdout, encoding="utf-8-sig", newline="") as stream:
        for r in csv.DictReader(stream):
            p = r["Page Number"]
            if r["Stock Book No."] == "3" and p.isdigit() and 1 <= int(p) <= 20:
                rows.append([r[x] for x in REF])
    assert proc.wait() == 0
    blob = json.dumps(rows, ensure_ascii=False, indent=1).encode()
    assert hashlib.sha256(blob).hexdigest() == (
        "93de80443d6af9ec7bdcc66d1f47e5785d4a9599f9b3c643e99b7b1bacc1f68e")
    by_id = defaultdict(list)
    for r in rows:
        if r[1]:
            by_id[int(re.match("[0-9]+", r[1])[0])].append(r)
    restored = defaultdict(list)
    checks = Counter()
    with open(HERE / "evidence.tsv", newline="") as evidence:
        for row in csv.DictReader(evidence, delimiter="\t"):
            p, b = int(row["sales"]), int(row["panel"])
            numbers = list(map(int, row["stock_ids"].split(",")))
            records = [by_id[n][0] for n in numbers if len(by_id[n]) == 1]
            for key, j in (("GRI_records", 0), ("GRI_folios", 9), ("GRI_amounts", 8)):
                assert row[key] == (",".join(r[j] or "_" for r in records) or "_")
            complete = len(records) == len(numbers)
            page_ok = all(r[9] == str(p) for r in records)
            cents = int(row["posted_cents"])
            money_ok = all(r[8] for r in records) and sum(
                Decimal(r[8])*100 for r in records) == cents
            status = ("missing" if not complete else "agree" if page_ok and money_ok
                      else "page" if money_ok else "amount" if page_ok else "both")
            assert status == row["check"]
            checks[status] += 1
            assert len(restored[p, b]) + 1 == int(row["position"])
            restored[p, b].append([cents, *numbers])
    truth = {"postings": [[p, b, lots] for (p, b), lots in restored.items()]}
    data = json.dumps(truth, separators=(",", ":")) + "\n"
    assert data == (ROOT / "tests/gt.json").read_text()
    print("Index comparisons", dict(checks))


if __name__ == "__main__":
    photos()
    reference()
