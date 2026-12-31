"""Recover the original exposures by video-only ranges, requiring ffmpeg.

Usage: python repro.py EMPTY_OUTPUT_DIRECTORY
No whole multimedia download. Every request is for a single indexed picture.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request


def encode(src, out, crf):
    subprocess.run([
        'ffmpeg', '-v', 'error', '-threads', '1', '-f', 'h264', '-r', '1', '-i', str(src),
        '-filter_threads', '1', '-map_metadata', '-1', '-an', '-sn', '-dn', '-map', '0:v:0',
        '-c:v', 'libx265', '-preset', 'medium',
        '-x265-params', 'no-info=1:pools=none:frame-threads=1:log-level=error',
        '-crf', str(crf), '-tag:v', 'hvc1', '-threads', '1', '-fflags', '+bitexact', str(out)
    ], check=True)
    os.utime(out, (1720000000, 1720000000))


def octets(url, start, size):
    span = f'{start}-{start+size-1}'
    req = urllib.request.Request(url, headers={'Range': 'bytes=' + span})
    time.sleep(1)
    with urllib.request.urlopen(req, timeout=90) as response:
        assert response.status == 206
        assert response.headers['Content-Range'].startswith('bytes ' + span + '/')
        data = response.read(size+1)
        assert len(data) == size
        return data


def annexb(sample, sps_pps):
    out = bytearray.fromhex(sps_pps)
    while sample:
        n = int.from_bytes(sample[:4], 'big')
        assert 0 < n <= len(sample)-4
        out.extend(b'\x00\x00\x00\x01')
        out.extend(sample[4:n+4])
        sample = sample[n+4:]
    return out


def digest(data):
    return hashlib.sha256(data).hexdigest()


def still(path, dest):
    import cv2 as cv
    from PIL import Image

    cv.setNumThreads(1)
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    for _ in range(30):
        ok, last = cap.read()
        assert ok
    cap.release()
    detail = Image.fromarray(last[300:840, 920:1920, ::-1])
    detail = detail.resize((780, 421), Image.Resampling.LANCZOS)
    detail.save(dest, "WEBP", quality=90, method=5)
    os.utime(dest, (1720000000, 1720000000))


def main(dest):
    info = json.loads(Path(__file__).with_name('archive.json').read_text())
    dest.mkdir(parents=True, exist_ok=True)
    assert not list(dest.iterdir())
    for key, item in sorted(info['clips'].items()):
        with tempfile.TemporaryDirectory() as root:
            src = Path(root)/'input.h264'
            with src.open('wb') as f:
                for offset, size in item['video_ranges']:
                    picture = octets(item['source'], offset, size)
                    final_i = annexb(picture, item['avc_headers'])
                    f.write(final_i)
            assert digest(src.read_bytes()) == item['annexb_sha256']
            path = dest/(key+'.mp4')
            encode(src, path, info['crf'])
            tail = Path(root)/'tail.h264'
            with tail.open('wb') as f:
                f.write(final_i)
                for offset, size in item['tail_ranges']:
                    f.write(annexb(octets(item['source'], offset, size), ''))
            assert digest(tail.read_bytes()) == item['tail_sha256']
            extra = dest/(key+'.webp')
            still(tail, extra)
            print(key, digest(path.read_bytes()) == item['mp4_sha256'],
                  digest(extra.read_bytes()) == item['webp_sha256'])
    order = sorted(info['clips'], key=lambda k: info['clips'][k]['source'].split('_')[-1])
    assert order.pop(11) == 'X'
    print(json.dumps({'order': order}))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
