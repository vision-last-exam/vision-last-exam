"""Retrieve first and last distinct-time PNG records, using only still-image archive ranges."""
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import time
import zlib


def remote(url, off, n):
    time.sleep(1)
    data = subprocess.check_output([
        'curl', '-sfSL', '-r', f'{off}-{off+n-1}', '--max-filesize', str(n),
        '--max-time', '100', '--retry', '3', '--retry-all-errors', url,
    ])
    assert len(data) == n
    return data


def pick(rows):
    for i in range(105, 127):
        if i == 116:
            continue
        hits = [r for r in rows if r['source_video'] == f'ta_i_seg_{i}.mp4'
                and int(r['frame_index']) % 30 != 0]
        if hits:
            yield hits[0]
            yield hits[-1]


def index(path):
    cfg = json.loads(path.read_text())
    urls = {}
    for f in cfg['files']:
        m = re.fullmatch(r'CraftSeg_CS-(\d+)_to_CS-(\d+)\.zip', f['key'])
        if not m:
            continue
        url = 'https://zenodo.org/records/23555763/files/'+f['key']
        for i in range(int(m[1]), int(m[2])+1):
            urls[f'CS-{i:04d}'] = (url, f['size'])
    return urls


def central(url, size):
    buf = remote(url, size-8192, 8192)
    pos = buf.index(b'PK\x01\x02')
    lookup = {}
    while buf[pos:pos+4] == b'PK\x01\x02':
        entry = struct.unpack_from('<4s6H3I5H2I', buf, pos)
        n, m, k = entry[10:13]
        name = buf[pos+46:pos+46+n].decode('utf-8')
        lookup[name.split('/')[-1]] = (entry[-1], entry[8], entry[4])
        pos += 46 + n + m + k
    return lookup


def run(rows, urls, out):
    cache = {}
    out.mkdir(exist_ok=True)
    for r in pick(rows):
        path = out/r['output_filename']
        if not path.exists():
            url, size = urls[r['frame_id']]
            if url not in cache:
                cache[url] = central(url, size)
            off, n, codec = cache[url][path.name]
            buf = remote(url, off, min(size-off, n+1024))
            i = 30 + sum(struct.unpack_from('<HH', buf, 26))
            data = buf[i:i+n]
            if codec == 8:
                data = zlib.decompress(data, -15)
            assert hashlib.sha256(data).hexdigest() == r['image_sha256']
            path.write_bytes(data)
        print(path.name, flush=True)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == r['image_sha256']


if __name__ == '__main__':
    import sys
    cfg = Path('23555763.json')
    if not cfg.exists():
        subprocess.run(['curl', '-fsSL', 'https://zenodo.org/api/records/23555763',
                        '-o', cfg], check=True)
    manifest = Path('CraftSeg_500_manifest.csv')
    if not manifest.exists():
        subprocess.run(['curl', '-fsSL', 'https://zenodo.org/records/23555763/files/CraftSeg_500_manifest.csv',
                        '-o', manifest], check=True)
    rows = list(csv.DictReader(manifest.open(encoding='utf-8-sig')))
    run(rows, index(cfg), Path(sys.argv[1]))
