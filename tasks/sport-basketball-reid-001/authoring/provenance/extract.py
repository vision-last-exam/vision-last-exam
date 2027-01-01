import concurrent.futures
import pathlib
import struct
import urllib.request
import zlib

url = "https://zenodo.org/api/records/21303900/files/UVY.zip/content"
entries = {}
for l in pathlib.Path("uvy.txt").read_text().splitlines():
    if l.startswith("UVY/") and len(l.rsplit(" ", 4)) == 5:
        n, method, cs, us, off = l.rsplit(" ", 4)
        entries[n] = (int(method), int(cs), int(us), int(off))


def fetch(n):
    m, cs, us, off = entries[n]
    req = urllib.request.Request(
        url + "?r=" + str(off), headers={"Range": f"bytes={off}-{off + cs + 1023}"}
    )
    with urllib.request.urlopen(req, timeout=40) as r:
        assert r.status == 206, (r.status, n)
        raw = r.read()
    h = struct.unpack_from("<4s5H3I2H", raw)
    start = 30 + h[-2] + h[-1]
    b = zlib.decompress(raw[start : start + cs], -15)
    assert len(b) == us
    path = pathlib.Path("raw") / n
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b)
    return str(path)


if __name__ == "__main__":
    import sys

    names = sys.argv[1:]
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as p:
        for n in p.map(fetch, names):
            print(n, flush=True)
