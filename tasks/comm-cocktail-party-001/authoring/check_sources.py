"""Post-hoc check against recordings and independent word alignments. Keep away from solver."""
import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from zipfile import ZipFile

import av
import numpy as np
from scipy.signal import resample_poly

TASK = Path(__file__).resolve().parents[1]
PANELS = ("TL","TR","BL","BR")
PERMS = list(permutations(range(4)))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def audio(path):
    with av.open(str(path)) as src:
        assert src.streams.audio[0].rate == 44100
        blocks = list(src.decode(audio=0))
        assert abs(blocks[0].time) < .0001
        return np.concatenate([b.to_ndarray().astype(float).mean(0) for b in blocks])


def si_sdr(y, x):
    x, y = x - x.mean(), y - y.mean()
    target = x * (x*y).sum() / (x*x).sum()
    return float(10*np.log10((target**2).sum() / ((y-target)**2).sum()))


def check(source, results):
    sources = json.loads((TASK/"authoring/sources.json").read_text())
    truth = json.loads((TASK/"tests/gt.json").read_text())
    if results:
        assert json.loads((results/"answer.json").read_text()) == truth
    assert set(truth) == set(sources) == {f"clip{i:02d}" for i in range(1,11)}
    used = set()
    sentences = set()
    stats = {}
    with ZipFile(source/"alignments.zip") as labels:
        for stem, records in sources.items():
            movie = TASK/"environment/assets"/(stem+".mp4")
            assert digest(movie) == records["sha256"]
            with av.open(str(movie)) as f:
                assert len(f.streams) == 2 and len(f.streams.audio) == len(f.streams.video) == 1
                assert f.streams.audio[0].channels == 1
                frames = list(f.decode(video=0))
                assert len(frames) == 75 and all(abs(x.time-i/25) < .0001 for i,x in enumerate(frames))
                pixels = np.stack([x.to_ndarray(format="gray") for x in frames])
                assert pixels.shape == (75,384,672)
            tiles = pixels.reshape(75,2,192,2,336).transpose(1,3,0,2,4).reshape(4,75,192,336)
            assert tiles[:,:,::3,::3].std(axis=(2,3)).min() > 7, (stem, "flat tile")
            waves, crops, starts, ends, speakers = [], [], [], [], set()
            active = np.ones(3000, dtype=bool)
            for panel in PANELS:
                row = records["panels"][panel]
                path = source/row["path"]
                speaker = path.parent.name
                assert digest(path) == row["sha256"] and row["sha256"] not in used
                used.add(row["sha256"])
                speakers.add(speaker)
                lines = labels.read(f"alignments/{speaker}/{path.stem}.align").decode().splitlines()
                words = [(int(a)//25, int(b)//25, w) for a,b,w in map(str.split,lines) if w not in ("sp","sil")]
                assert len(words) == 6 and [w for a,b,w in words] == truth[stem][panel].split()
                sentences.add(truth[stem][panel])
                starts.append(words[0][0])
                ends.append(words[-1][1])
                mask = np.zeros(3000, dtype=bool)
                for a,b,w in words:
                    assert 0 <= a < b <= 3000
                    mask[a:b] = True
                active &= mask
                x,y = row["center"]
                with av.open(str(path)) as f:
                    crops.append(np.stack([fr.to_ndarray(format="gray")[y-32:y+32,x-56:x+56]
                                           for fr in f.decode(video=0)]))
                wave = audio(path)
                wave -= wave.mean()
                waves.append(np.pad(wave/np.sqrt(np.mean(wave**2)), (0,132300-len(wave))))
            assert len(speakers) == 4 and active.any()
            low = tiles[:,:,1::3,1::3].astype(float)
            distance = np.array([[np.abs(tile-crop).mean() for crop in crops] for tile in low])
            assert np.max(np.diag(distance)) < 5 and list(distance.argmin(1)) == list(range(4))
            corr = np.corrcoef(audio(movie)[:132300],np.sum(waves,axis=0))[0,1]
            assert corr > .99
            stat = dict(overlap_ms=int(active.sum()), span_ms=min(ends)-max(starts),
                        max_tile_mae=round(float(np.max(np.diag(distance))),3),
                        mix_correlation=round(float(corr),6))
            if results:
                rep = json.loads((results/stem/"prediction.json").read_text())
                assert rep["movie_sha256"] == digest(movie) and rep["control"] == "sync"
                assert rep["transcripts"] == truth[stem]
                estimates = results/stem/"second.npy"
                assert rep["tracks_sha256"] == digest(estimates)
                tracks = np.load(estimates, allow_pickle=False).astype(float)
                ref = resample_poly(np.stack(waves),160,441,axis=-1)
                matrix = np.array([[si_sdr(t,x) for x in ref] for t in tracks])
                ranked = sorted(((matrix[range(4),p].mean(),p) for p in PERMS),reverse=True)
                assert ranked[0][1] == (0,1,2,3) and ranked[0][0] > ranked[1][0]
                stat.update(best_db=round(float(ranked[0][0]),2), second_db=round(float(ranked[1][0]),2))
            stats[stem] = stat
    assert len(used) == len(sentences) == 40
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--results", type=Path)
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
