"""Retrain the image-based joint prior and the landmark heatmaps. See refit.py."""

import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import onnx
import torch
from torch import nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from geometry import triplet


def export(model, name, dest):
    model = model.eval().cpu()
    out = dest / (name + ".onnx")
    torch.onnx.export(
        model,
        torch.zeros(2, 3, 96, 96),
        out,
        input_names=["image"],
        output_names=[name],
        dynamic_axes={"image": {0: "batch"}, name: {0: "batch"}},
        opset_version=16,
        dynamo=False,
    )
    onnx.checker.check_model(onnx.load(out))
    print(name, hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)


def layer(a, b, k=3, s=1):
    return nn.Sequential(
        nn.Conv2d(a, b, k, s, k // 2, bias=False), nn.BatchNorm2d(b), nn.SiLU()
    )


def net():
    return nn.Sequential(
        layer(3, 24, 5, 2),
        layer(24, 32, 3, 2),
        layer(32, 32),
        layer(32, 48, 3, 2),
        layer(48, 48),
        layer(48, 80, 3, 2),
        layer(80, 72),
        layer(72, 32, 1),
        nn.Flatten(),
        nn.Linear(32 * 6 * 6, 128),
        nn.SiLU(),
        nn.Linear(128, 3),
    )


def train_prior(x, q, out, steps=4000, seed=2952):
    torch.set_num_threads(3)
    torch.manual_seed(seed)
    random = np.random.default_rng(seed)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    print("backend", dev, flush=True)
    rec = q.copy().reshape(-1, 3)
    rec[::2, 0] *= -1
    base = np.array([0.1, 1.4, 1.5])
    y = torch.tensor((rec - base) * 3, device=dev, dtype=torch.float32)
    xx = torch.tensor(x.transpose(0, 3, 1, 2).copy(), device=dev, dtype=torch.uint8)
    model = net().to(dev)
    optim = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.008)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optim, 0.002, total_steps=steps, pct_start=0.07, final_div_factor=6
    )
    B = 64
    start = time.time()
    last = []
    for i in range(1, steps + 1):
        choose = torch.as_tensor(random.integers(0, len(x), size=B), device=dev)
        ims = xx[choose].float() * (1.0 / 127.5) - 1
        g = torch.tensor(
            random.uniform(0.90, 1.1, (B, 1, 1, 1)), device=dev, dtype=torch.float
        )
        b = torch.tensor(
            random.uniform(-0.06, 0.06, (B, 3, 1, 1)), device=dev, dtype=torch.float
        )
        v = model(ims * g + b)
        loss = F.smooth_l1_loss(v, y[choose], beta=0.07)
        optim.zero_grad(set_to_none=True)
        loss.backward()
        optim.step()
        scheduler.step()
        last.append(loss.detach())
        if i % 250 == 0 or i in (10, 50, steps):
            z = torch.stack(last).mean().item()
            last = []
            print(i, round(time.time() - start, 1), round(z, 6), flush=True)
    export(model, "prior", out)


class Mark(nn.Module):
    def __init__(self):
        super().__init__()
        self.s = nn.Sequential(layer(3, 20, 5, 2), layer(20, 32, 3, 2), layer(32, 32))
        self.m = nn.Sequential(layer(32, 48, 3, 2), layer(48, 48), layer(48, 64))
        self.d = nn.Sequential(
            layer(64, 80, 3, 2), layer(80, 96), layer(96, 64), layer(64, 48, 1)
        )
        self.j = nn.Sequential(layer(112, 64), layer(64, 32))
        self.h = nn.Sequential(layer(64, 40), layer(40, 32), nn.Conv2d(32, 12, 1))

    def forward(self, x):
        u = self.s(x)
        v = self.m(u)
        w = self.d(v)
        t = self.j(torch.cat((v, F.interpolate(w, scale_factor=2)), dim=1))
        return self.h(torch.cat((u, F.interpolate(t, scale_factor=2)), dim=1))


def train_landmarks(x, q, p, out, steps=5600, seed=8125):
    torch.manual_seed(seed)
    torch.set_num_threads(3)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    uv = np.stack([triplet(q[:, s], s, p) for s in [0, 1]], axis=1)
    y = torch.tensor(uv.reshape(-1, 12, 2), device=dev, dtype=torch.float32)
    xx = torch.tensor(x.transpose(0, 3, 1, 2).copy(), device=dev, dtype=torch.uint8)
    model = Mark().to(dev).to(memory_format=torch.channels_last)
    optim = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.008)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optim, 0.002, total_steps=steps, pct_start=0.07, final_div_factor=6
    )
    B = 48
    start = time.time()
    rng = np.random.default_rng(seed)
    print(
        "training landmarks",
        dev,
        xx.shape,
        sum(w.numel() for w in model.parameters()),
        flush=True,
    )
    grid = torch.arange(24, device=dev, dtype=torch.float32).view(1, 1, 1, 24) + 0.5
    for i in range(1, steps + 1):
        choose = torch.as_tensor(rng.integers(0, len(x), size=B), device=dev)
        ims = xx[choose].float() * (1.0 / 127.5) - 1
        g = torch.tensor(
            rng.uniform(0.85, 1.15, (B, 1, 1, 1)), device=dev, dtype=torch.float
        )
        b = torch.tensor(
            rng.uniform(-0.08, 0.08, (B, 3, 1, 1)), device=dev, dtype=torch.float
        )
        im = ims * g + b
        u = y[choose]
        if rng.random() < 0.55:
            a, k = rng.integers(-7, 8, 2).tolist()
            im = torch.roll(im, shifts=(a, k), dims=(2, 3))
            u = u + torch.tensor([k / 4, a / 4], device=dev)
        dx = grid - u[:, :, 0, None, None]
        dy = grid.transpose(2, 3) - u[:, :, 1, None, None]
        mp = torch.exp(-(dx * dx + dy * dy) / (2 * 0.92**2))
        pred = model(im)
        loss = ((pred - mp).square() * (1 + mp * 4)).mean() * 175
        optim.zero_grad(set_to_none=True)
        loss.backward()
        optim.step()
        scheduler.step()
        if i % 250 == 0 or i in (10, 50, steps):
            print(i, round(time.time() - start, 1), round(loss.item(), 6), flush=True)
    export(model, "landmarks", out)
