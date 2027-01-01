"""Audit repeated base positions and same-page raised marks. Run with python -B."""
from collections import defaultdict
from pathlib import Path
import json
import re
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import audit

# Half-open image ROIs around the marks only, manually located in A.jpg.
# Include the mixed M/V pair, not just clear examples of one sign.
BOXES = {
    'A1.12+14': (2510, 145, 2700, 198),
    'A1.6': (905, 97, 1030, 141),
    'A2.1': (288, 229, 400, 280),
    'A2.6': (1640, 265, 1748, 322),
    'A2.10': (2290, 293, 2400, 341),
    'A3.3': (490, 400, 612, 451),
    'A3.4+6': (624, 414, 742, 462),
}


def components(image, cutoff):
    result = {}
    for name, (x, y, right, bottom) in BOXES.items():
        pixels = {(i, j) for i in range(x, right) for j in range(y, bottom)
                  if image.getpixel((i, j)) < cutoff}
        regions = []
        while pixels:
            queue = [pixels.pop()]
            for i, j in queue:
                for u in range(i-1, i+2):
                    for v in range(j-1, j+2):
                        if (u, v) in pixels:
                            pixels.remove((u, v))
                            queue.append((u, v))
            if len(queue) >= 100:
                xs, ys = zip(*queue)
                regions.append([min(xs), min(ys), max(xs)-min(xs)+1, max(ys)-min(ys)+1])
        result[name] = sorted(regions)
    return result


def compare(anchors, key, trial):
    positions = defaultdict(list)
    signs, incorrect, only_context = [], [], []
    for i, (offsets, ref, answer) in enumerate(zip(anchors, key, trial)):
        line = 'AB'[i//4] + str(i%4+1)
        assert len(offsets) == len(ref) == len(answer)
        for j, (k, gold, pred) in enumerate(zip(offsets, ref, answer), 1):
            name = f'{line}.{j}'
            if gold != pred:
                incorrect.append(name)
            if gold[2] != pred[2]:
                signs.append(name)
            elif gold != pred:
                only_context.append(name)
            for slot, delta in ((0,-1), (1,0), (3,1), (4,2)):
                if gold[slot] == '_':
                    assert pred[slot] == '_'
                    continue
                positions[f'{line}:{k+delta}'].append((name, gold[slot], pred[slot]))
    unique = {}
    for position, votes in positions.items():
        assert len(set(v[1] for v in votes)) == 1
        errors = [[name, ref, pred] for name, ref, pred in votes if ref != pred]
        if errors:
            unique[position] = errors
    return dict(entry_errors=len(incorrect), sign_errors=signs,
                wrong_signs_excluding_A1_14=len(set(signs)-{'A1.14'}),
                context_only_entries=only_context,
                base_slots=sum(map(len, positions.values())),
                distinct_base_positions=len(positions),
                wrong_base_slots=sum(map(len, unique.values())),
                positions_with_any_wrong_copy=len(unique),
                positions_with_all_copies_wrong=sum(len(x)==len(positions[p])
                                                    for p,x in unique.items()),
                mismatches=unique)


def main():
    audit.audit_source()
    im = Image.open(ROOT/'environment/assets/A.jpg').convert('L')
    gt = json.loads((ROOT/'tests/gt.json').read_text())
    anchors = [list(map(int, row.split())) for row in re.findall(
        r'^Line \d+ +([\d ]+)$', (ROOT/'instruction.md').read_text(), re.M)]
    assert len(anchors) == len(gt) == 8
    runs = []
    for i in '123':
        answer = json.loads((HERE.parent/'astra-xhigh'/i/'answer.json').read_text())
        assert len(answer) == 8
        runs.append(compare(anchors, gt, answer))
    return dict(components_xywh={t:components(im,t) for t in range(120, 191, 10)}, runs=runs)


if __name__ == '__main__':
    report = json.loads(json.dumps(main()))
    assert report == json.loads((HERE/'result.json').read_text())
    for run in report['runs']:
        assert run['mismatches']['B4:32'] == [['B4.3','e','o'], ['B4.4','e','o']]
    print(json.dumps(report, indent=1))
