"""Collision experiment on independent random assignments of tubing."""
import random,sys
from pathlib import Path
from scipy.stats import beta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
import cuff
r=random.Random(208674)
plan=list(range(0,384,4))
def one():
    return cuff.cord(plan,r.choices((1,2,3),k=96))
n=20000
count=sum(one()==one() for _ in range(n))
print(n,count,beta.ppf(.99,count+1,n-count)**.5)
