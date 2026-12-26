"""Resolve the two creator-hosted inputs at image build time only."""
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def download(spec):
    if "share" in spec:
        # The creator's public download page requests a temporary link.
        base = spec["share"]
        request = Request(base + "/unlock", data=b"{}", headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=30) as response:
            ticket = json.load(response)["ticket"]
        url = base + "/content?" + urlencode({"ticket": ticket})
    else:
        url = spec["url"]
    with urlopen(url, timeout=90) as response:
        data = response.read(spec["bytes"] + 1)
    if len(data) != spec["bytes"] or hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("recording differs from the pinned input")
    return data


def main(folder):
    recordings = json.loads(Path(__file__).with_name("recordings.json").read_text())
    folder.mkdir(parents=True, exist_ok=True)
    for filename in ("01.mp4", "02.mp4"):
        spec = recordings[filename]
        for attempt in range(3):
            try:
                payload = download(spec)
                break
            except (OSError, KeyError, ValueError) as error:
                if attempt == 2:
                    raise RuntimeError(f"Could not retrieve and verify {filename}") from error
                time.sleep(2 ** attempt)
        (folder / filename).write_bytes(payload)
        print(filename, spec["sha256"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
