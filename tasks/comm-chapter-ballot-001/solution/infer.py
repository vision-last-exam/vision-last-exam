"""Join the worked palaeographic readings of the filing cards to the register."""

from pathlib import Path
import json, sys

ROLL = [
    [
        "Luillier",
        "Cantor Vaudetar",
        "L du Belloy",
        "Courcellis",
        "Henry",
        "A Cambray",
        "Quentin",
        "Meleun",
        "Louviers",
        "Pompadour",
        "Picart",
        "Cerisay",
        "Samxon",
        "Lenfant",
        "Chasteaupers",
        "Condurier",
    ],
    [
        "Compains",
        "Simonis",
        "G Cambray",
        "Louet",
        "Rochechouart",
        "Bourcier",
        "Hacqueville",
        "Garin",
        "Legay",
        "Lailly",
        "Saulay",
        "M du Bellay",
        "Reffuge",
        "Fabry",
        "Boucart",
        "Michel",
        "Ruzé",
    ],
    [
        "Gannay",
        "Besançon",
        "Parpas",
        "Gaignon",
        "Brissonnet",
        "Poncher",
        "Gobaille",
        "Emery",
        "Paris",
        "Prevost",
        "Chambon",
        "Juvenel",
        "Mesnart",
        "Basin",
    ],
]


def tally(cards):
    records = {}
    for card in cards.values():
        for record in card:
            recipient = record["recipient"][0]
            person = record["speaker"]
            assert person not in records
            records[person] = recipient
            if "for" in record:
                assert record["for"] not in records
                records[record["for"]] = recipient.lower()
    assert set(records) == set(sum(ROLL, [])) and len(records) == 47
    return {
        "columns": ["".join(records[person] for person in column) for column in ROLL]
    }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    data = json.loads(Path(__file__).with_name("readings.json").read_text())
    assert sorted(data) == sorted(f.name for f in root.glob("record_*.webp"))
    out = json.dumps(tally(data))
    if "--write" in sys.argv:
        (root / "answer.json").write_text(out + "\n")
    print(out)
