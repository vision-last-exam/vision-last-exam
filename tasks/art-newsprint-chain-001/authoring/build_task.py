import json, re, random, os, shutil
from pathlib import Path
from PIL import Image

ROOT = Path(r'E:\vle-contribution\repo\tasks\art-newsprint-chain-001')
ANN = Path(r'E:\vle-contribution\news_reading\annotations.json')
PAGES = Path(r'E:\vle-contribution\news_reading\pages_19000123_full')
ISSUE = 'SNP27646518-19000123'
EXCLUDE_PREFIXES = {'427b4447', 'aa06601b'}

(ROOT / 'environment' / 'assets').mkdir(parents=True, exist_ok=True)
(ROOT / 'solution').mkdir(parents=True, exist_ok=True)
(ROOT / 'tests').mkdir(parents=True, exist_ok=True)
(ROOT / 'authoring' / 'evidence').mkdir(parents=True, exist_ok=True)

anns = json.loads(ANN.read_text(encoding='utf-8'))
srcs = sorted({x['target']['source'] for x in anns if f'/{ISSUE}-' in x['target'].get('source', '')})
assert len(srcs) == 3, srcs

# Convert and copy real page scans losslessly to PNG (no EXIF/provenance metadata).
sizes = {}
for i, src in enumerate(srcs, 1):
    sid = re.search(r'/zefys/([^/]+)/', src).group(1)
    im = Image.open(PAGES / f'p{i}.jpg').convert('RGB')
    assert sid.endswith(f'-2-{i}-0-0'), sid
    out = ROOT / 'environment' / 'assets' / f'page_{i:02d}.png'
    im.save(out, optimize=True)
    sizes[f'page_{i:02d}.png'] = [im.width, im.height]

# Select article-tagged annotations and drop the one thematic/ambiguous pair noted in authoring.
selected = []
for pi, src in enumerate(srcs, 1):
    for x in anns:
        if x['target'].get('source') != src:
            continue
        vals = [b.get('value', '') for b in x.get('body', [])]
        tag = next((v for v in vals if not v.startswith(('next_part:', 'prev_part:'))), '')
        if not tag.startswith('article'):
            continue
        fid = x['id'].lstrip('#')
        if any(fid.startswith(p) for p in EXCLUDE_PREFIXES):
            continue
        selected.append((pi, fid, x, tag, vals))

assert len(selected) == 31, len(selected)
by_fid = {fid: (pi, x, tag, vals) for pi, fid, x, tag, vals in selected}
assert len(by_fid) == 31

# Deterministically assign shuffled IDs with zero relation to page/reading order.
fids = [fid for _, fid, _, _, _ in selected]
rng = random.Random(20261228)
rng.shuffle(fids)
fid_to_rid = {fid: f'R{i+1:02d}' for i, fid in enumerate(fids)}

def parse_polygon(sel, w, h):
    val = sel.get('value', '')
    if 'xywh=pixel:' in val:
        x0, y0, ww, hh = map(float, val.split('pixel:', 1)[1].split(','))
        pts = [(x0, y0), (x0 + ww, y0), (x0 + ww, y0 + hh), (x0, y0 + hh)]
    else:
        pts = [(float(xx), float(yy)) for xx, yy in re.findall(r'([-+0-9.eE]+),([-+0-9.eE]+)', val)]
    assert len(pts) >= 3
    clean = []
    for x, y in pts:
        x = min(max(x, 0.0), float(w))
        y = min(max(y, 0.0), float(h))
        clean.append([round(x, 1), round(y, 1)])
    return clean

regions = []
for pi, fid, x, tag, vals in selected:
    page_name = f'page_{pi:02d}.png'
    w, h = sizes[page_name]
    poly = parse_polygon(x['target']['selector'], w, h)
    regions.append({'id': fid_to_rid[fid], 'page': page_name, 'polygon': poly})
regions.sort(key=lambda r: r['id'])

# Reconstruct maximal ordered chains from reciprocal next/prev links.
def get_link(vals, key):
    for v in vals:
        if v.startswith(key + ':'):
            return v.split(':', 1)[1]
    return None

chains_fid = []
for fid, (pi, x, tag, vals) in by_fid.items():
    if tag == 'article_head':
        nxt = get_link(vals, 'next_part')
        if nxt and nxt != 'unknown' and nxt in by_fid:
            assert get_link(by_fid[nxt][3], 'prev_part') == fid, (fid, nxt)
            chain = [fid, nxt]
            chains_fid.append(chain)
        else:
            raise AssertionError(f'unlinked head {fid} {vals}')
    elif tag == 'article_tail':
        prv = get_link(vals, 'prev_part')
        assert prv in by_fid, (fid, prv)

assert len(chains_fid) == 7, len(chains_fid)
assert all(len(c) == 2 for c in chains_fid)
used = {x for c in chains_fid for x in c}
assert len(used) == 14
singles = [fid for fid in by_fid if fid not in used]
assert len(singles) == 17

expected_chains = sorted([[fid_to_rid[a], fid_to_rid[b]] for a, b in chains_fid])
regions_doc = {'image_size': sizes, 'regions': regions}
(ROOT / 'environment' / 'assets' / 'regions.json').write_text(json.dumps(regions_doc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
gt_doc = {
    'task': 'vle/art-newsprint-chain-001',
    'valid_region_ids': [f'R{i:02d}' for i in range(1, 32)],
    'expected_chains': expected_chains,
}
(ROOT / 'tests' / 'gt.json').write_text(json.dumps(gt_doc, indent=2) + '\n', encoding='utf-8')

# Save authoring map (source provenance and link evidence) outside public assets.
authoring_map = {
    'source_issue': ISSUE,
    'source_pages': srcs,
    'excluded_ambiguous_pair': sorted(EXCLUDE_PREFIXES),
    'id_map': {fid_to_rid[fid]: {
        'source_annotation_id': fid,
        'page': f'page_{by_fid[fid][0]:02d}.png',
        'source_tag': by_fid[fid][2],
        'links': [v for v in by_fid[fid][3] if v.startswith(('next_part:', 'prev_part:'))],
    } for fid in fids},
    'expected_chains_source_ids': chains_fid,
    'expected_chains_region_ids': expected_chains,
}
(ROOT / 'authoring' / 'gt_source_map.json').write_text(json.dumps(authoring_map, indent=2) + '\n', encoding='utf-8')

print('sizes', sizes)
print('regions', len(regions), 'chains', len(expected_chains))
print('expected_chains', expected_chains)
for c in expected_chains:
    ids = [fid for fid in fids if fid_to_rid[fid] in c]
    print(c, [(by_fid[f][0], f[:8], by_fid[f][2]) for f in ids])
