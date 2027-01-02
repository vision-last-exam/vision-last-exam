"""Pass-probability of binary VLE designs for a weak per-egg sex signal.
Model: solver labels each query egg independently correct with prob p (binomial).
Threshold k_min = smallest k with P(Bin(n,.5) >= k) < 0.01 (VLE review: random-guess pass rate < 1%)."""
from scipy.stats import binom, norm
import json
out=[]
for n in [7,12,24,50,100,200,300,434,500]:
    k=next(k for k in range(n+2) if binom.sf(k-1,n,.5)<0.01)
    row={'n':n,'k_min':k,'k_frac':round(k/n,3),'p_rand':float(binom.sf(k-1,n,.5))}
    for p in [0.55,0.58,0.60,0.62,0.65,0.71]:
        row[f'pass@p={p}']=round(float(binom.sf(k-1,n,p)),4)
    row['all_correct@p=0.62']=float(0.62**n)
    out.append(row)
for r in out: print(r)
json.dump(out,open('../analysis/power_designs.json','w'),indent=1)
# cohort-pair design: two cohorts of m eggs (all F vs all M); decide which is F from mean score. d' from AUC (binormal)
print('cohort design: per-pair P(correct) =Phi(d*sqrt(m/2)); need >=7 pairs for random<1%')
for auc in [0.55,0.58,0.60,0.65]:
    d=2**.5*norm.ppf(auc)
    for m in [25,50,75]:
        pc=norm.cdf(d*(m/2)**.5); print(f'AUC {auc} d={d:.3f} m={m}: pair P={pc:.3f}, 7 pairs all-correct={pc**7:.3f}, eggs needed={14*m}')
