"""Recover every transcript from neutral, numbered MP4s, two checkpoints and a vocabulary."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from engine import TILES, asr, check, extractor, media, recognizer, visual
from grammar import Lattice, lexicon, sentence


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Reader:
    def __init__(self, weights, device):
        self.device = device
        self.separator = extractor(weights).to(device)
        self.phones = recognizer(weights, phones=True).to(device)
        check(weights/"phones.json")
        vocab = json.loads((weights/"phones.json").read_text())
        self.lattice = Lattice(lexicon(vocab, phones=True))

    def separate(self, sound, faces):
        estimates = self.separator(sound.to(self.device), faces.to(self.device))
        return estimates.reshape(4, -1).cpu()

    @torch.inference_mode()
    def read(self, movie, out=None, control="sync"):
        mix, tiles = media(movie)
        faces = visual(tiles)
        if control == "still":
            mid = faces.size(1)//2
            faces = faces[:, mid:mid+1].expand_as(faces).contiguous()
        if control == "cycle":
            faces = faces.roll(1, dims=0)
        first = self.separate(mix.expand(4, -1).contiguous(), faces)
        gains = torch.linalg.lstsq(first.T, mix, driver='gelsd').solution
        scaled = gains[:, None] * first
        # Leave each target in the mixture by subtracting the other three estimates.
        residual = mix - scaled.sum(0)
        inputs = scaled + residual
        second = self.separate(inputs/inputs.abs().amax(-1, keepdim=True).clamp_min(1.e-9), faces)
        logp = asr(self.phones, second.to(self.device)).cpu().numpy()
        slots = [self.lattice.decode(x) for x in logp]
        texts = {k: sentence(row) for k, row in zip(TILES, slots, strict=True)}
        if out:
            out.mkdir(parents=True, exist_ok=True)
            np.save(out/"second.npy", second.numpy())
            report = dict(movie_sha256=digest(movie), control=control, transcripts=texts,
                          slot_log_mass=slots, gains=gains.tolist(), tracks_sha256=digest(out/"second.npy"))
            (out/"prediction.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        return texts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movies", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", choices=["cuda","cpu"], default="cpu")
    parser.add_argument("--control", choices=["sync","still","cycle"], default="sync")
    args = parser.parse_args()
    torch.manual_seed(0)
    torch.set_num_threads(2)
    reader = Reader(args.weights, args.device)
    answer = {}
    for i in range(1,11):
        stem = f"clip{i:02d}"
        movie = args.movies/(stem+".mp4")
        answer[stem] = reader.read(movie, args.output/stem, args.control)
        print(stem, digest(movie), flush=True)
    (args.output/"answer.json").write_text(json.dumps(answer, indent=2)+"\n")


if __name__ == "__main__":
    main()
