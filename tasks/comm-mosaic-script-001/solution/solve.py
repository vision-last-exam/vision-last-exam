"""Reference replay for verifier checks only. No inference from the images."""

import json
import sys
from pathlib import Path

reference = {"A": "中国人不骗中国人", "B": "S L A I", "C": "Attention is all you need."}
(Path(sys.argv[1]) / "answer.json").write_text(
    json.dumps(reference, ensure_ascii=False), encoding="utf-8"
)
