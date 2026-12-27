"""Inference primitives for an offline, single-video, four-panel diagnostic."""
from pathlib import Path
from types import SimpleNamespace
from importlib.util import find_spec
import hashlib
import sys

import av
import numpy as np
import torch
import torchaudio
import yaml
from safetensors.torch import load_file
from scipy.signal import resample_poly
from torch.nn import functional as F

TILES = ("TL", "TR", "BL", "BR")
SAMPLE_RATE = 16000
TORCH_VOCAB = ("-", "<s>", "</s>", "<unk>", *torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_labels()[1:])
HASHES = {
    "av.pt": "0e60209aab0b31c38deea4ab116100acbbf3a07db8bc559f796f118da1a767d5",
    "asr.safetensors": "8aa76ab2243c81747a1f832954586bc566090c83a0ac167df6f31f0fa917d74a",
    "phones.pt": "3173bde9e9ce490fa0f989e413c42f25bc1820c020adc1e6b9b87025b3cfcc5e",
    "phones.json": "d732ab2456c0c017930001dc9af0b41b3b93d25b2eb9740bf9d925508d7d87d0",
}


def check(path):
    with path.open("rb") as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != HASHES[path.name]:
            raise ValueError(f"Wrong checkpoint: {path.name}")


def media(path):
    with av.open(str(path)) as c:
        if len(c.streams.audio) != 1 or c.streams.audio[0].channels != 1:
            raise ValueError("One mono stream required")
        frames = list(c.decode(video=0))
        if not np.allclose([f.time for f in frames], np.arange(len(frames))/25, atol=1e-4):
            raise ValueError("25 fps starting at t=0 required")
        gray = np.stack([f.to_ndarray(format='gray') for f in frames])
    with av.open(str(path)) as c:
        blocks = list(c.decode(audio=0))
        sr = blocks[0].sample_rate
        if abs(blocks[0].time) > 0.0001:
            raise ValueError("Audio start time is not zero")
        mix = np.concatenate([f.to_ndarray().reshape(-1) for f in blocks]).astype('float32')
    audio = resample_poly(mix,SAMPLE_RATE,sr)[:len(frames)*640]
    if len(audio)!=len(frames)*640 or np.max(abs(audio))<1.e-8:
        raise ValueError('Insufficient audio')
    tiles = gray.reshape(len(frames),2,192,2,336).transpose(1,3,0,2,4)
    return torch.from_numpy(audio/np.max(abs(audio))), torch.from_numpy(tiles.reshape(4,len(frames),192,336))


def visual(tiles, side=336, offset=0):
    # A centered square face crop, with vertical edge replication where the source was cropped.
    _,_,h,w = tiles.shape
    if side <= 0 or side % 2:
        raise ValueError("Use an even, positive crop side")
    m = max(0,(side-h)//2, (side-w)//2)
    padded = F.pad(tiles.float(),(m,m,m,m),'replicate')
    y,x = m+(h-side)//2,m+(w-side)//2
    gray = F.interpolate(padded[:,:,y:y+side,x:x+side],(112,112),mode="bilinear",
                         align_corners=False,antialias=True)
    index = (torch.arange(gray.size(1))+offset).clamp(0,gray.size(1)-1)
    return (gray[:,index]/255.-0.4161)/0.1688


def overlap_add(x, stride):
    # ClearVoice 0.1.2 unconditionally calls .cuda() in its overlap-add.
    # Fold sums the same overlapping synthesis windows on the caller's device.
    batch,time,width = x.shape
    length = stride*(time-1)+width
    return F.fold(x.transpose(1,2), (1,length), (1,width), stride=(1,stride)).reshape(batch,length)


def extractor(weights):
    path=weights/'av.pt'
    check(path)
    cvroot=Path(find_spec("clearvoice").origin).parent
    # Import the published model module without loading the package's online downloader.
    sys.path.insert(0,str(cvroot / "models"))
    try:
        import av_mossformer2_tse.av_mossformer2 as cv
    finally:
        sys.path.pop(0)
    cv.overlap_and_add = overlap_add
    conf = yaml.safe_load((cvroot/"config/inference/AV_MossFormer2_TSE_16K.yaml").read_text())
    args=SimpleNamespace(**{k:SimpleNamespace(**v) if isinstance(v,dict) else v for k,v in conf.items()})
    args.use_cuda=0
    args.device=torch.device('cpu')
    net=cv.AV_MossFormer2_TSE_16K(args).model
    state=torch.load(path,map_location="cpu",weights_only=True,mmap=True)["model"]
    net.load_state_dict({k.removeprefix("module."):v for k,v in state.items()},strict=True)
    return net.eval()


def recognizer(weights, phones=False):
    path=weights/('phones.pt' if phones else 'asr.safetensors')
    check(path)
    if phones:
        net=torchaudio.models.wav2vec2_large_lv60k(aux_num_out=392)
        raw=torch.load(path,map_location='cpu',weights_only=True)
        del raw['wav2vec2.masked_spec_embed']  # training only
    else:
        net=torchaudio.models.wav2vec2_base(aux_num_out=len(TORCH_VOCAB))
        raw=load_file(path)
    state={}
    for k,v in raw.items():
        k=k.removeprefix("wav2vec2.").replace("lm_head.","aux.")
        if k.startswith("encoder."):
            k=k.replace("encoder.","encoder.transformer.",1)
        elif k.startswith("feature_projection."):
            k="encoder."+k
        state[k]=v
    net.load_state_dict(state,strict=True)
    return net.eval()


@torch.inference_mode()
def asr(net, tracks):
    x=F.layer_norm(tracks, tracks.shape[-1:])
    logits=net(x)[0]
    return logits.log_softmax(-1)


def greedy(logp):
    return ''.join(TORCH_VOCAB[i] for i in logp.argmax(-1).unique_consecutive().tolist() if i).replace('|',' ').strip().lower()
