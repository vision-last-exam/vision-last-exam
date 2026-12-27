"""Optional author-side download of just the native movie. Run with Python -I."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile
import zlib

URL = "https://zenodo.org/records/21529070/files/Videos.zip"
MEMBER = "Videos/Record_2022-6-28_13-9-17_csi0.mp4"
TOTAL = 1_085_947_754
START, STOP = 69, 242_839_932  # local header through data descriptor, exclusive stop
SIZE, PACKED, CRC = 249_050_235, 242_839_745, 0x00D8E5E7
BLOCK = 8 * 1024**2


def directory():
    return Path(tempfile.mkdtemp(prefix="vle-waggle-", dir="/tmp"))


def get(span):
    a, b = span
    path = directory() / "part"
    response = subprocess.check_output([
        "curl", "-q", "-fsS", "--proto", "=https", "--retry", "3", "--max-time", "300",
        "--range", f"{a}-{b-1}", "--max-filesize", str(b-a), "--output", str(path),
        "--write-out", "%{http_code} %header{content-range}", URL,
    ], text=True)
    if response.strip() != f"206 bytes {a}-{b-1}/{TOTAL}" or path.stat().st_size != b-a:
        raise ValueError("unexpected range response")
    print(a, b, path, flush=True)
    return path


def fetch(read=get):
    tail = read((TOTAL-65536, TOTAL))
    with zipfile.ZipFile(tail) as archive:
        m = next(i for i in archive.infolist() if i.file_size)
        if (m.filename, m.header_offset+TOTAL-65536, m.compress_type, m.file_size,
                m.compress_size, m.CRC) != (MEMBER, START, 8, SIZE, PACKED, CRC):
            raise ValueError("unexpected central directory")
    # Fixed output names; never extract archive paths or run bundled programs.
    spans = [(a, min(a+BLOCK, STOP)) for a in range(START, STOP, BLOCK)]
    movie = directory() / "native.mp4"
    decoder = zlib.decompressobj(-15)
    digest = sha256()
    n = crc = 0
    with ThreadPoolExecutor(max_workers=3) as pool, movie.open("xb") as out:
        for (a, b), part in zip(spans, pool.map(read, spans), strict=True):
            buf = part.read_bytes()
            if a == START:
                name, extra = struct.unpack_from("<HH", buf, 26)
                if (buf[:4] != b"PK\x03\x04" or buf[30:30+name] != MEMBER.encode()
                        or 30+name+extra+PACKED+16 != STOP-START):
                    raise ValueError("bad local header")
                buf = buf[30+name+extra:]
            if b == STOP:
                if buf[-16:] != struct.pack("<4sIII", b"PK\x07\x08", CRC, PACKED, SIZE):
                    raise ValueError("bad data descriptor")
                buf = buf[:-16]
            data = decoder.decompress(buf, min(SIZE-n+1, 2*BLOCK))
            n += len(data)
            if decoder.unconsumed_tail or decoder.unused_data or n > SIZE:
                raise ValueError("unexpected compressed payload")
            crc = zlib.crc32(data, crc)
            digest.update(data)
            out.write(data)
    if not decoder.eof or (n, crc) != (SIZE, CRC):
        raise ValueError("movie integrity check failed")
    print(digest.hexdigest(), movie)


if __name__ == "__main__":
    fetch()
