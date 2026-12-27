# Deterministic scorer for variant C (PROTOCOL_C.md f60ff304...).
import json, csv, re, numpy as np
L=['SMOOTH','SLIGHT','MODERATE']; ORD={c:i for i,c in enumerate(L)}; NCLASS=8; MINREC=6
def extract_json_obj(text):
    s=text.strip(); dec=json.JSONDecoder()
    for m in re.finditer(r'\{',s):
        try:
            obj,end=dec.raw_decode(s[m.start():])
            if isinstance(obj,dict) and 'answers' in obj: return obj
        except Exception: pass
    return None
def score(text,key):
    obj=extract_json_obj(text) if isinstance(text,str) else text
    if isinstance(obj,dict) and isinstance(obj.get('answers'),dict): ans_raw=obj['answers']
    elif isinstance(obj,dict) and not ('answers' in obj): ans_raw=obj
    else: ans_raw={}
    ans={str(k).strip().upper():str(v).strip().upper() for k,v in ans_raw.items()}
    qids=sorted(key); preds={q:ans.get(q) for q in qids}; invalid=[q for q in qids if preds[q] not in ORD]
    cor=[q for q in qids if preds[q]==key[q]]; acc=len(cor)/len(qids) if qids else 0
    rec={c:sum(preds[q]==c for q in qids if key[q]==c)/max(1,sum(key[q]==c for q in qids)) for c in L}
    macro=float(np.mean(list(rec.values()))) if qids else 0
    mae=float(np.mean([abs(ORD[preds[q]]-ORD[key[q]]) for q in qids if preds[q] in ORD] + [2 for q in invalid])) if qids else 0
    two=sum((preds[q] in ORD) and abs(ORD[preds[q]]-ORD[key[q]])>=2 for q in qids)
    valid=len(invalid)==0 and len(qids)>0
    binary=int(valid and all(rec[c]>=MINREC/NCLASS-1e-12 for c in L) and two==0)
    confusion={t:{p:sum(1 for q in qids if key[q]==t and preds[q]==p) for p in L+['INVALID']} for t in L}
    return {'accuracy':acc,'macro_recall':macro,'per_class_recall':rec,'n':len(qids),'n_correct':len(cor),'n_invalid':len(invalid),'ordinal_mae':mae,'errors_ge2_steps':two,'binary_pass':binary,'confusion':confusion,'predictions':{q:preds[q] for q in qids}}
if __name__=='__main__':
    import sys
    key={r['item_id']:r['cls'] for r in csv.DictReader(open(sys.argv[1],encoding='utf-8-sig')) if r['item_id'].startswith('Q')}
    print(json.dumps(score(open(sys.argv[2],encoding='utf-8').read(),key),indent=1))
