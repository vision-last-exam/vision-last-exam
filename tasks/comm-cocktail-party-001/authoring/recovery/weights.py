"""Download the public model files before offline inference, verifying individual SHA-256s."""
import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
import hashlib
import subprocess
from engine import HASHES, check

MODELS = {
    "av.pt": ("alibabasglab/AV_MossFormer2_TSE_16K","last_best_checkpoint.pt"),
    "phones.pt": ("facebook/wav2vec2-lv-60-espeak-cv-ft","pytorch_model.bin"),
    "phones.json": ("facebook/wav2vec2-lv-60-espeak-cv-ft","vocab.json"),
    "asr.safetensors": ("facebook/wav2vec2-base-960h","model.safetensors"),
}


def obtain(folder, name):
    path = folder/name
    if not path.exists():
        repo, filename = MODELS[name]
        url = f"https://modelscope.cn/models/{repo}/resolve/master/{filename}"
        with NamedTemporaryFile(dir=folder, delete=False) as tmp:
            temp = Path(tmp.name)
        try:
            subprocess.run(["curl","-fsSL","--retry","2","--max-time","1200",
                            "--proto","=https","--output",str(temp),url], check=True)
            with temp.open("rb") as f:
                if hashlib.file_digest(f,"sha256").hexdigest() != HASHES[name]:
                    raise ValueError(f"Upstream checkpoint checksum changed for {name}")
            temp.rename(path)
        finally:
            temp.unlink(missing_ok=True)
    check(path)
    print(name, "verified")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--english",action="store_true", help="Also fetch the optional spelling baseline")
    args = cli.parse_args()
    args.folder.mkdir(exist_ok=True,parents=True)
    for name in MODELS:
        if name != "asr.safetensors" or args.english:
            obtain(args.folder, name)
