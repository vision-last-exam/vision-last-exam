import json,itertools,sys
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent
rows=json.loads((p/(sys.argv[1] if len(sys.argv)>1 else 'dense_results_corrected.json')).read_text());gt=[7,8,6];summary=[]
for hh in [.4,.44,.48]:
 rs=sorted([r for r in rows if r['horizon_height']==hh],key=lambda r:r['drive']);cost=np.array([r['scores'] for r in rs]);assign=sorted((float(sum(cost[i,c] for i,c in enumerate(cs))),tuple(c+1 for c in cs)) for cs in itertools.permutations(range(8),3))
 summary.append({'horizon_height':hh,'assignment':assign[0][1],'assignment_cost':assign[0][0],'runner_up_assignment':assign[1][1],'assignment_margin':assign[1][0]-assign[0][0],'ground_truth_assignment_cost_validation_only':sum(cost[i,g-1] for i,g in enumerate(gt))})
for d in [1,2,3]:
 rr=[r for r in rows if r['drive']==d]
 print(d,[(r['horizon_height'],r['valid_pairs'],r['winner'],round(r['margin'],4),round(r['scores'][gt[d-1]-1],4)) for r in rr])
print(summary)
(p/'assignment_summary.json').write_text(json.dumps(summary,indent=2))
