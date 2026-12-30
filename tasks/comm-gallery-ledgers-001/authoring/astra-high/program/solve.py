"""Assemble the concordance from manually transcribed witnesses.

Usage from the packet directory:
    python solve.py               # run checks
    python solve.py --write       # also create answer.json
    python solve.py --check       # also verify an existing answer.json
"""
import json
import sys
from decimal import Decimal
from pathlib import Path

def rows(path):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.partition('#')[0].split()
        if fields:
            yield fields

def cents(amount):
    n = Decimal(amount) * 100
    assert int(n) == n and n > 0
    return int(n)

def numbers(s):
    if '-' in s:
        x, y = map(int, s.split('-'))
        assert 0 < x < y
        return list(range(x, y+1))
    items = sorted(map(int, s.split('+')))
    assert min(items) > 0 and len(items) == len(set(items))
    return items

def assemble():
    # Each number indexes the physical stock amount to which it belongs.
    # Register one amount for both numbers on the line for 154 and 155.
    stock = {}
    for label, ref, usd, *_ in rows("stock.txt"):
        ids = numbers(label)
        for n in ids:
            assert n not in stock
            row = tuple(ids) if '+' in label else (n,)
            stock[n] = (row, cents(usd), int(ref))

    idx = json.loads(Path("index.json").read_text())
    seen = set()
    panels = {}
    for fp, *lines in rows("sales.txt"):
        f, p = map(int, fp.split('.'))
        assert 1 <= p <= len(idx[str(f)]) and (f,p) not in panels and lines
        lots = []
        for label in lines:
            ids = numbers(label)
            assert not seen.intersection(ids)
            seen.update(ids)
            amounts = {}
            for n in ids:
                stock_row, amount, ref = stock[n]
                assert set(stock_row) <= set(ids)
                assert ref and abs(ref-f) <= 1
                amounts[stock_row] = amount
            lots.append([sum(amounts.values()), *ids])
        panels[f,p] = lots
    assert set(stock) - seen == {99, 356}
    expected = {}
    for f, *data in rows('totals.txt'):
        for t in data:
            p, amount = t.split('=')
            expected[int(f), int(p)] = cents(amount)
    totals = {fp:sum(lot[0] for lot in lots) for fp,lots in panels.items()}
    assert totals == expected, totals.items() ^ expected.items()
    print(len(panels), 'panels,', sum(map(len,panels.values())), 'lots,',
          len(seen), 'stock numbers,', sum(totals.values()), 'cents')
    return {"postings":[[f,p,lots] for (f,p),lots in sorted(panels.items())]}

if __name__ == "__main__":
    buf = (json.dumps(assemble(),separators=(',',':'))+'\n').encode()
    assert len(buf) <= 2**20
    if '--write' in sys.argv:
        with open('answer.json','xb') as out:
            out.write(buf)
    if '--check' in sys.argv or '--write' in sys.argv:
        assert Path('answer.json').read_bytes() == buf
        print('Output verified,', len(buf), 'bytes')
