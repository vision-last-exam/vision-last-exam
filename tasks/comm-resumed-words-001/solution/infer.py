"""Apply the restart definition to the worked diplomatic readings."""

from pathlib import Path
import unicodedata as ud
import sys, json, re


def groups(line):
    # Tokenize before undoing the strokes. Mark each as kept, struck or partial.
    line = "".join(
        c
        for c in ud.normalize("NFD", line.casefold())
        if c == "\u0336" or not ud.category(c).startswith("M")
    )
    out = []
    for group in re.finditer(r"(?:[^\W\d_]\u0336*)+", line):
        seq = re.findall(r"[^\W\d_]\u0336*", group[0])
        count = sum(len(ch) > 1 for ch in seq)
        token = "".join(ch[0] for ch in seq)
        out.append(
            (
                token,
                "kept" if not count else "struck" if len(seq) == count else "fragment",
            )
        )
    return out


def derive(ledger, root):
    out = []
    for record in ledger:
        p = record["page"]
        assert (root / f"page{p:02}.webp").is_file()
        words = groups(record["reading"])
        for i, (word, status) in enumerate(words):
            if status != "struck" or len(word) < 2:
                continue
            if i and words[i - 1][1] != "kept":
                continue
            candidate = []
            for w, flag in words[i + 1 :]:
                if flag != "kept":
                    break
                if w == word:
                    if candidate:
                        out.append([p, word, len(candidate)])
                    break
                candidate.append(w)
    return {"returns": out}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = derive(
        json.loads(Path(__file__).with_name("readings.json").read_text()), root
    )
    print(json.dumps(result))
    if "--write" in sys.argv:
        (root / "answer.json").write_text(json.dumps(result) + "\n")
