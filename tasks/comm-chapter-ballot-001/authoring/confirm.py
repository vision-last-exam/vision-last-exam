"""Independent transcription check using only e-NDP PAGE XML and image crops."""

from pathlib import Path
from xml.etree.ElementTree import parse
from PIL import Image
from collections import Counter
import sys, json, re, unicodedata
import numpy as np

root = Path(sys.argv[1])
task = Path(__file__).resolve().parents[1]
base = task / "environment" / "assets"


def clean(s):
    s = unicodedata.normalize("NFKD", s.lower()).replace("ç", "c")
    return " ".join("".join(ch for ch in s if not unicodedata.combining(ch)).split())


def lines(i):
    p = next(root.rglob(f"{i:04d}_[LR]*.xml"))
    return parse(p).findall(".//{*}TextLine")


def words(l):
    return clean(l.findtext("{*}TextEquiv/{*}Unicode") or "")


def page(n):
    return " ".join(map(words, lines(n)))


def who(label):
    # Resolve the two Cambrays and the two men called du Bellay by given name.
    label = label.replace("belloy", "bellay")
    if "cambray" in label:
        return ("ambrosius" if "ambros" in label else "guillermus") + " cambray"
    if "bellay" in label:
        return ("ludovicus" if "ludovic" in label else "martinus") + " du bellay"
    for stem in [
        "vaudetar",
        "cantor",
        "courcellis",
        "henry",
        "quentin",
        "meleu",
        "melleu",
        "louviers",
        "pompadour",
        "picart",
        "cerisay",
        "samxon",
        "lenfant",
        "chasteaupers",
        "condurier",
        "luillier",
        "compains",
        "simonis",
        "louet",
        "rochechouart",
        "bourcier",
        "hacqueville",
        "garin",
        "legay",
        "lailly",
        "saulay",
        "reffuge",
        "fabry",
        "boucart",
        "michel",
        "ruze",
        "gannay",
        "besancon",
        "parpas",
        "gaignon",
        "briconnet",
        "brissonnet",
        "poncher",
        "gobaille",
        "hemery",
        "emery",
        "de paris",
        "prevost",
        "chambon",
        "juvenel",
        "menart",
        "mesnart",
        "basin",
    ]:
        if stem in label:
            return {
                "vaudetar": "cantor",
                "melleu": "meleu",
                "briconnet": "brissonnet",
                "hemery": "emery",
                "menart": "mesnart",
            }.get(stem, stem)
    raise ValueError(label)


def register():
    out = [[], [], []]
    for l in lines(1):
        b = l.find("{*}Baseline")
        if b is None:
            continue
        x, y = map(int, b.attrib["points"].split()[0].split(","))
        if 590 <= y <= 1430:
            out[int(x > 1000) + int(x > 1650)].append((y, who(words(l))))
    result = [[name for _, name in sorted(v)] for v in out]
    assert list(map(len, result)) == [16, 17, 14] and len(set(sum(result, []))) == 47
    return result


def votes():
    # Use the grammatical subject in each clause, not the names of witnesses.
    p = page(13) + " " + page(14) + " " + page(15)
    p = p[p.index("dominus cantor alter") : p.index("quodquidem scrutinium")]
    records = re.split(r"(?=\b(?:dominus cantor alter|magister ))", p)
    records = [s.strip() for s in records if s.strip()]
    assert len(records) == 45, len(records)
    ans = {}
    ledger = []
    for record in records:
        lead = re.split(r"\b(?:alter|adjuratus|adiuratus|tam pro)\b", record)[0]
        name = who(lead)
        rest = re.split(r"\b(?:elegit|nominavit|postulavit)\b", record)[-1]
        key = [v for v in ["gobaille", "poncher", "hacqueville", "rely"] if v in rest]
        assert len(key) == 1, (record, rest)
        v = key[0][0].upper()
        assert name not in ans
        ans[name] = v
        ledger.append([name, v])
        if "procuratorio" in record:
            proxy = who(
                record.split("procuratorio", 1)[1]
                .split("adjuratus")[0]
                .split("nominavit")[0]
            )
            assert proxy not in ans
            ans[proxy] = v.lower()
            ledger[-1].append(proxy)
    assert len(ans) == 47
    return ans, ledger


def validate():
    rows = register()
    vote, ledger = votes()
    gt = json.loads((task / "tests/gt.json").read_text())["columns"]
    assert ["".join(vote[p] for p in col) for col in rows] == gt
    # Check every declaration in the solution ledger against the separately read XML.
    cards = json.loads((task / "solution/readings.json").read_text())
    rec = json.loads(Path(__file__).with_name("clippings.json").read_text())
    assert len(cards) == len(rec) == 41 and set(cards) == {r["record"] for r in rec}

    def canonical(t):
        return {
            "L du Belloy": "ludovicus du bellay",
            "M du Bellay": "martinus du bellay",
            "G Cambray": "guillermus cambray",
            "A Cambray": "ambrosius cambray",
            "Paris": "de paris",
            "Meleun": "meleu",
            "Cantor Vaudetar": "cantor",
        }.get(t, clean(t))

    expanded = []
    for item in sorted(rec, key=lambda z: (z["image"], z["lines"])):
        for statement in cards[item["record"]]:
            q = [canonical(statement["speaker"]), statement["recipient"][0]]
            if "for" in statement:
                q.append(canonical(statement["for"]))
            expanded.append(q)
    assert expanded == ledger, [(a, b) for a, b in zip(expanded, ledger) if a != b]
    t = page(16)
    assert re.search(
        r"quadraginta septem.*vigintiquatuor in magistrum gerardum gobaille viginti et unus in magistrum stephanum poncher unus in magistrum nicolaum de hacqueville et unus in .*johannem de rely",
        t,
    )
    assert Counter("".join(gt).upper()) == Counter(G=24, P=21, H=1, R=1)
    print(
        "Reconciled 47 roll positions with all 45 declarations and the separate tally. Proxies:",
        [l for l in ledger if len(l) == 3],
    )
    # Compare all full-width scans to re-decoded originals. Verify text baselines lie inside crops.
    images = {
        num: Image.open(next(root.rglob(f"{num:04d}_[LR]*.jpeg"))).convert("RGB")
        for num in [1, 13, 14, 15]
    }
    err = []
    for r in rec + [
        {
            "record": "electors.webp",
            "image": 1,
            "bounds": [0, 506, images[1].width, 1510],
            "lines": [6, 52],
        }
    ]:
        i = r["image"]
        b = r["bounds"]
        a = np.asarray(images[i].crop(b), float)
        test = np.asarray(Image.open(base / r["record"]).convert("RGB"))
        assert test.shape == a.shape
        err.append(abs(a - test).mean())
        for l in lines(i)[r["lines"][0] - 1 : r["lines"][1]]:
            for pos in l.find("{*}Baseline").attrib["points"].split():
                x, y = map(int, pos.split(","))
                assert b[0] <= x < b[2] and b[1] <= y < b[3]
    assert max(err) < 6
    print("Verified", len(err), "images. Maximum crop MAE", max(err))


if __name__ == "__main__":
    validate()
