"""Compile unordered registration landmarks from source frames before encoding."""

import av
import json
from pathlib import Path
import sys
from export import order, resize, HERE, timeline, rearrange


def measure(root, letter, code, cut):
    start, stop, x, y, w, h = cut
    frames, cards, *_ = json.loads((HERE / "observations.json").read_text())[code]
    raw = json.loads((HERE / "centers.json").read_text())[code]
    clicks = {int(t): points for t, points in raw.items() if int(t) <= stop}
    visible = dict(zip(frames, cards.split()))
    links = {
        "7311": [[590, 2, 622, 3], [590, 3, 656, 3], [656, 3, 660, 3]],
        "9075": [[544, 1, 565, 0]],
    }.get(code, [])
    result = dict(
        start=start,
        end=stop,
        window=[x, y, w, h],
        shallow=bool(links),
        links=links,
        reverse=frames[0] > frames[1],
        shows={},
        motion={},
    )
    result["views"] = {}
    clock = timeline(letter, cut)
    indices, key = rearrange(letter)
    anchors = {clock[indices[k]]: k for k in range(561 - 9 * len(key), 561, 9)}
    with av.open(str(root / ("video_" + code + ".mp4"))) as video:
        st = video.streams.video[0]
        st.thread_count = 1
        scale = st.width / 640
        for j, f in enumerate(video.decode(video=0)):
            if j > stop:
                break
            if j not in clicks and j not in visible and j not in anchors:
                continue
            plane = resize(f, cut).to_ndarray()[:540]
            if j in visible:
                result["shows"][visible[j]] = plane[10::20, 10::20].tobytes().hex()
            if j in anchors:
                result["views"][anchors[j]] = (
                    plane[56:472:32, 80:880:32].tobytes().hex()
                )
            if j in clicks:
                marks = []
                for u, v in clicks[j]:
                    col = round((u * scale - x) * 960 / w)
                    row = round((v * scale - y) * 540 / h)
                    patch = plane[row - 24 : row + 24 : 3, col - 24 : col + 24 : 3]
                    assert patch.shape == (16, 16), (code, j, row, col)
                    marks.append([col // 16, row // 16, patch.tobytes().hex()])
                result["motion"][str(j)] = sorted(marks)
    result["shows"] = dict(sorted(result["shows"].items()))
    result["views"] = dict(sorted(result["views"].items()))
    return result


if __name__ == "__main__":
    src, folder = map(Path, sys.argv[1:3])
    for letter, (code, cut) in order().items():
        if len(sys.argv) > 3 and letter not in sys.argv[3]:
            continue
        record = measure(src, letter, code, cut)
        (folder / (letter + ".json")).write_text(json.dumps(record, indent=1) + "\n")
        print(letter, len(record["motion"]), flush=True)
