"""Image only a previously recorded and hash-checked billet."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from wood import slides, negatives
from film import render


def expose(record, assets):
    for line in (record/'sha256.txt').read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((record/name).read_bytes()).hexdigest() == digest
    r = json.loads((record/'ticket.json').read_text())
    sheet = np.load(record/'wood.npy')
    assets.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(r['seed']+1)
    negatives(assets, rng, sheet, r['inspection'], r['corners'])
    slides(assets, rng, sheet, r)
    render(assets, r)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('record', type=Path)
    parser.add_argument('assets', type=Path)
    expose(**vars(parser.parse_args()))
