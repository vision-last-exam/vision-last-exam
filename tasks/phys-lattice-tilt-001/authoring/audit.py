"""Sensitivity to the number of iterations. Uses no answer values."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"solution"))
from infer import study

print("largest retained sample",study(Path(sys.argv[1]),(8,12,16,20,24,28,35),True))
