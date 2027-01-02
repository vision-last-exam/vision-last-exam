"""Count how many of the GPT-6-Astra (Codex) transductive grid configurations reproduce the private GT.

Reads either the solver's full transductive_*.json (key 'records', last record = real query)
or the compact query_transductive_*.json saved here (key 'query_record').
GT is B,A,A,A,A (A=+1); GT lives only in tests/ and authoring/.
"""
import json, sys, collections

GT = [-1, 1, 1, 1, 1]
for fn in sys.argv[1:]:
    d = json.load(open(fn))
    q = d['query_record'] if 'query_record' in d else d['records'][-1]
    n = len(q)
    hit = sum(1 for v in q.values() if v['pred'] == GT)
    p1 = collections.Counter('A' if v['pred'][0] == 1 else 'B' for v in q.values())
    perpair = [sum(1 for v in q.values() if v['pred'][i] == GT[i]) for i in range(5)]
    print(fn.split('/')[-1], f"configs={n} exact_pass={hit} ({hit/n:.0%}) pair1={dict(p1)} "
          f"per-pair-correct-counts={perpair}")
