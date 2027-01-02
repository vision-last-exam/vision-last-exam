"""PREREG §2: V2 information-existence check (reference solver R) + shortcut audit.
Usage: python3 -I v2_feas.py <draw s> [--nq 150] [--seeds 3] [--epochs 30] [--device cuda:0] [--threads N]
Writes analysis/v2/draw{s}_nq{nq}.json"""
import argparse, glob, hashlib, io, json, os, time
import numpy as np, torch, torch.nn as nn, torchvision
from PIL import Image
ap = argparse.ArgumentParser()
ap.add_argument('s', type=int); ap.add_argument('--nq', type=int, default=150)
ap.add_argument('--seeds', type=int, default=3); ap.add_argument('--epochs', type=int, default=30)
ap.add_argument('--device', default='cuda:0'); ap.add_argument('--threads', type=int, default=8)
ap.add_argument('--stage', default='HH19'); ap.add_argument('--tag', default='')
ap.add_argument('--skip_cnn', action='store_true'); ap.add_argument('--smoke', action='store_true'); ap.add_argument('--probe', action='store_true')
a = ap.parse_args()
torch.set_num_threads(a.threads)
ROOT = '/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility'
OUT = f'{ROOT}/analysis/v2'; os.makedirs(OUT, exist_ok=True)
sel = json.load(open('/tmp/hshen14_sexing_vle/selection.json'))
rows = sorted([r for r in sel if r['stage'] == a.stage], key=lambda r: r['egg'])
if a.smoke: rows=[r for r in rows if os.path.exists(f"/tmp/hshen14_sexing_vle/cache/{a.stage}_{r['egg']:04d}.npz")]; OUT='/tmp/hshen14_sexing_vle/smoke'; os.makedirs(OUT,exist_ok=True)
H = lambda s: hashlib.sha256(s.encode()).hexdigest()

def task_png(crop):  # exact task-asset preprocessing: percentile 8-bit, 256 bilinear, PNG round-trip
    x = crop.astype(np.float64); lo, hi = np.percentile(x, [0.5, 99.5])
    b = (np.clip((x - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(b).resize((256, 256), Image.BILINEAR)
    bio = io.BytesIO(); im.save(bio, format='PNG', optimize=True)
    return np.array(Image.open(io.BytesIO(bio.getvalue()))), len(bio.getvalue())

X, feats, feats8, y, eggs, meta = [], [], [], [], [], []
for r in rows:
    d = np.load(f"/tmp/hshen14_sexing_vle/cache/{a.stage}_{r['egg']:04d}.npz")
    crop, full, heart = d['crop'], d['full'].astype(np.float64), d['heart']
    img8, nbytes = task_png(crop)
    c = crop.astype(np.float64); fm = full[full > 0]
    p = lambda v, q: np.percentile(v, q)
    feats.append([c.mean(), c.std(), *[p(c, q) for q in (1, 5, 50, 95, 99)], fm.mean(), fm.std(),
                  *[p(fm, q) for q in (1, 5, 50, 95, 99)], (fm > p(fm, 99)).mean(), (full > 0).mean(),
                  heart[0], heart[1], float(heart[0] < 1150 or heart[0] > 3000 - 1150)])
    h = np.bincount(img8.ravel(), minlength=256) / img8.size; ent = -(h[h > 0] * np.log2(h[h > 0])).sum()
    feats8.append([img8.mean(), img8.std(), ent, nbytes])
    X.append(img8); y.append(r['gt']); eggs.append(r['egg']); meta.append([r['egg'], r['grade'], r['real'], r['lowq']])
X = np.stack(X); y = np.array(y); eggs = np.array(eggs)
feats, feats8, meta = map(np.array, (feats, feats8, meta))
q = []
for g in (1, 0):
    idx = [i for i in range(len(y)) if y[i] == g]
    idx.sort(key=lambda i: H(f"vle-sex-q{a.s}-{eggs[i]}")); q += idx[:a.nq]
q = np.array(sorted(q)); tr = np.setdiff1d(np.arange(len(y)), q)
if a.probe:  # Amendment A1.3: score the 16 blind-kit queries; exclude all 24 kit eggs from training
    key = json.load(open(f'{ROOT}/blind/key_private/probe_key.json'))
    pos = {e: i for i, e in enumerate(eggs)}
    q = np.array([pos[v[1]] for k, v in sorted(key.items()) if k.startswith('Q')])
    kit = [pos[v[1]] for v in key.values()]; tr = np.setdiff1d(np.arange(len(y)), kit); a.nq = 8
k_need = {150: 171, 100: 117, 8: 14}.get(a.nq, -1)

def top_rule(score):  # top nq scores -> female
    o = np.argsort(-score, kind='stable'); pred = np.zeros(len(score), int); pred[o[:a.nq]] = 1
    return int((pred == y[q]).sum())
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
res = {'draw': a.s, 'nq_per_sex': a.nq, 'n_train': int(len(tr)), 'n_query': int(len(q)), 'k_needed': k_need,
       'stage': a.stage, 'n_train_female': int(y[tr].sum())}
for name, F in [('shortcut_a_rawstats', feats), ('shortcut_b_png8stats', feats8), ('meta_not_exposed', meta)]:
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(F[tr], y[tr])
    sc = m.predict_proba(F[q])[:, 1]
    res[name] = {'correct': top_rule(sc), 'auc': float(roc_auc_score(y[q], sc)), 'scores': sc.tolist()}
print(json.dumps(res), flush=True)
if a.skip_cnn:
    json.dump(res, open(f'{OUT}/draw{a.s}_nq{a.nq}{a.tag}_shortcuts.json', 'w'), indent=1); raise SystemExit

dev = torch.device(a.device)
MEAN, STD = 0.449, 0.226
def aug_batch(xb, g):
    # xb uint8 (B,256,256) -> float tensor (B,3,224?) keep 256; any-angle rotation, flips, RRC 0.8-1, gamma
    B = xb.shape[0]; t = torch.from_numpy(xb).float().div(255).unsqueeze(1).to(dev)
    gam = torch.empty(B, 1, 1, 1, device=dev).uniform_(0.7, 1.4, generator=g); t = t.clamp_min(1e-6) ** gam
    ang = torch.empty(B, device=dev).uniform_(0, 2 * np.pi, generator=g)
    sc = torch.empty(B, device=dev).uniform_(0.8, 1.0, generator=g).sqrt()  # area scale -> side
    fx = torch.where(torch.rand(B, device=dev, generator=g) < .5, -1., 1.)
    fy = torch.where(torch.rand(B, device=dev, generator=g) < .5, -1., 1.)
    tx = (torch.rand(B, device=dev, generator=g) - .5) * 2 * (1 - sc); ty = (torch.rand(B, device=dev, generator=g) - .5) * 2 * (1 - sc)
    cos, sin = torch.cos(ang) * sc, torch.sin(ang) * sc
    th = torch.stack([torch.stack([cos * fx, -sin * fy, tx], 1), torch.stack([sin * fx, cos * fy, ty], 1)], 1)
    grid = nn.functional.affine_grid(th, t.shape, align_corners=False)
    t = nn.functional.grid_sample(t, grid, align_corners=False, padding_mode='zeros')
    return ((t - MEAN) / STD).repeat(1, 3, 1, 1)
def prep(xb):
    t = torch.from_numpy(xb).float().div(255).unsqueeze(1).to(dev); return ((t - MEAN) / STD).repeat(1, 3, 1, 1)
probs = []; times = []
for seed in range(a.seeds):
    t0 = time.time(); torch.manual_seed(seed); g = torch.Generator(device=dev); g.manual_seed(seed)
    net = torchvision.models.resnet18(); net.load_state_dict(torch.load(os.path.expanduser('~/.cache/torch/hub/checkpoints/resnet18-f37072fd.pth')))
    net.fc = nn.Linear(512, 1); net.to(dev)
    opt = torch.optim.AdamW(net.parameters(), lr=3e-4, weight_decay=1e-4)
    steps = a.epochs * int(np.ceil(len(tr) / 32)); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    rng = np.random.default_rng(seed); Xt, yt = X[tr], y[tr]
    for ep in range(a.epochs):
        net.train(); perm = rng.permutation(len(tr))
        for i in range(0, len(tr), 32):
            b = perm[i:i + 32]; out = net(aug_batch(Xt[b], g)).squeeze(1)
            loss = nn.functional.binary_cross_entropy_with_logits(out, torch.from_numpy(yt[b]).float().to(dev))
            opt.zero_grad(); loss.backward(); opt.step(); sch.step()
    net.eval(); ps = []
    with torch.no_grad():  # TTA: 4 rotations x flip
        for i in range(0, len(q), 64):
            xb = prep(X[q[i:i + 64]]); acc = 0
            for k in range(4):
                for f in (False, True):
                    z = torch.rot90(xb, k, (2, 3)); z = torch.flip(z, (3,)) if f else z
                    acc = acc + torch.sigmoid(net(z).squeeze(1))
            ps.append((acc / 8).cpu().numpy())
    probs.append(np.concatenate(ps)); times.append(time.time() - t0)
    print(f'seed {seed} done {times[-1]:.0f}s single auc {roc_auc_score(y[q], probs[-1]):.3f}', flush=True)
P = np.mean(probs, 0)
res['R'] = {'correct': top_rule(P), 'auc': float(roc_auc_score(y[q], P)),
            'per_seed_correct': [top_rule(p) for p in probs], 'per_seed_auc': [float(roc_auc_score(y[q], p)) for p in probs],
            'sec_per_seed': times, 'scores': P.tolist(), 'query_eggs': eggs[q].tolist(), 'query_y': y[q].tolist(), 'device': a.device, 'threads': a.threads, 'epochs': a.epochs}
res['R']['pass'] = res['R']['correct'] >= k_need
json.dump(res, open(f'{OUT}/draw{a.s}_nq{a.nq}{a.tag}.json', 'w'), indent=1)
print(json.dumps(res['R']), flush=True)
