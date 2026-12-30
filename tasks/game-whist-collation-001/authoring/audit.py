"""Independent historical-record route to tests/gt.json, no imports from solution."""
from pathlib import Path
from hashlib import sha256
import json
import random
import sys

HERE = Path(__file__).resolve().parent
SEATS = "NESW"
SUITS = "HCDS"
RANK = "23456789TJQKA"
PACK = {s+r for s in SUITS for r in RANK}
# Board, table, trick, compass, impression, edited reading.
ERRATA = [(3, 1, 9, "S", "H5", "S5"),
          (3, 2, 12, "W", "HA", "CA"),
          (23, 1, 6, "S", "S4", "C4")]


def source():
    deals = []
    raw = (HERE / "record.txt").read_text().splitlines()
    listings = (HERE / "holdings.txt").read_text().splitlines()
    recap = (HERE / "recap.txt").read_text().splitlines()
    assert len(raw) == 70 and len(listings) == len(recap) == 35
    for d in range(1, 36):
        line = listings[d-1].split()
        assert len(line) == 16
        hands = [set() for _ in SEATS]
        for k, cards in enumerate(line):
            hands[k%4].update(SUITS[k//4]+r for r in cards if r != "-")
        if d == 2:
            assert "DJ" in hands[0] & hands[3] and "DK" not in set.union(*hands)
            hands[3].remove("DJ")
            hands[3].add("DK")
        assert set.union(*hands) == PACK
        tables = []
        for t in [1, 2]:
            i, u, turned, arrows, *tricks = raw[(d-1)*2+t-1].split()
            assert int(i) == d and int(u) == t and len(tricks) == len(arrows) == 13
            assert (turned in hands[d%4]) == (d != 21)
            g = [[row[j:j+2] for j in range(0, 8, 2)] for row in tricks]
            for q, v, j, seat, orig, replacement in ERRATA:
                if q == d and t == v:
                    pos = SEATS.index(seat)
                    assert g[j-1][pos] == orig and replacement in hands[pos]
                    g[j-1][pos] = replacement
            assert all(set(col) == hand for col, hand in zip(zip(*g), hands))
            tables.append((turned[0], arrows, g))
        assert tables[0][0] == tables[1][0]
        deals.append((tables, list(map(int, recap[d-1].split()))))
    return deals


def historical_index():
    # The recorded packets are the original eight column strips in order.
    rng = random.Random(984221606)
    packets = list(zip(*[rng.sample(range(1, 36), 35) for _ in range(7)]))
    results = []
    provisional = []
    deck = [s+r for s in "CDHS" for r in "A23456789TJQK"]
    balance = 1
    arrow_errata = []
    for d, (tables, recap) in enumerate(source(), 1):
        wins = []
        score = []
        for t, (trump, arrows, g) in enumerate(tables, 1):
            order = []
            remaining = set(PACK)
            start = (d+1)%4
            for j, trick in enumerate(g, 1):
                if arrows[j-1] != SEATS[start]:
                    arrow_errata.append((d, t, j, arrows[j-1], SEATS[start]))
                led = trick[start][0]
                for p, card in enumerate(trick):
                    if card[0] != led:
                        assert all(later[p][0] != led for later in g[j:])
                    remaining.remove(card)
                pool = [c for c in trick if c[0] == trump] or [c for c in trick if c[0] == led]
                winner = max(pool, key=lambda c: RANK.index(c[1]))
                start = trick.index(winner)
                order.append(winner)
            assert not remaining
            wins.append(order)
            score.append(sum(row.index(card) in (0, 2) for row, card in zip(g, order)))
        provisional.append(dict(
            packets=[d-1]+[n-1 for n in packets[d-1]],
            cards=[[[deck.index(c) for c in row] for row in g] for _, _, g in tables],
            leaders=[[SEATS.index(a) for a in arrows] for _, arrows, _ in tables],
            wins=[[r.index(w) for r, w in zip(g, seq)] for (_, _, g), seq in zip(tables, wins)],
            ns=score,
        ))
        assert score == recap
        balance += recap[0]-recap[1]
        where = {c: j for j, row in enumerate(tables[1][2], 1) for c in row}
        links = [[where[card] for card in col] for col in zip(*tables[0][2])]
        results.append(dict(packets=list(packets[d-1]), links=links, captures=wins, balance=balance))
    print("Lead disagreements (board, table, trick, printed, replay)", arrow_errata)
    assert len(arrow_errata) == 8 and balance == 4
    all_ns = [[7, 6]] + [list(map(int, line.split())) for line in (HERE/"recap.txt").read_text().splitlines()]
    rounds = [[sum(t) for t in zip(*all_ns[i:i+12])] for i in (0, 12, 24)]
    assert rounds == [[62, 56], [83, 85], [83, 83]]  # separate report on PDF p168
    digest = sha256(json.dumps(provisional).encode()).hexdigest()
    assert digest == "4d8b3a4200cc5f0470d6e01ca796e48b60a6a5f467c18c9dd5c23aeb78af992b"
    return {"boards": results}


if __name__ == "__main__":
    data = historical_index()
    if len(sys.argv) == 2:
        Path(sys.argv[1]).write_text(json.dumps(data) + "\n")
    else:
        assert data == json.loads((HERE.parent/"tests/gt.json").read_text())
