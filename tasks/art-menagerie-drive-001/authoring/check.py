"""Compare the reconstructed camera readings with the pre-imaging ledger afterwards."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.sparse.csgraph import floyd_warshall
from scipy.optimize import linear_sum_assignment

head='elephant rabbit narwhal deer giraffe ram rooster boar rhinoceros owl walrus duck mouse panda cat dog lion fox horse zebra hippo cow monkey frog toucan bat peacock fish snail butterfly crab octopus'.split()
prop='umbrella anchor apple carrot jug teapot flower cactus mushroom key shovel hammer scissors sun moon heart violin lantern envelope bell candle sailboat skeleton crown bottle icecream pinwheel hourglass lyre wheat kite gift'.split()

def first_cycle(weight,pairs):
    # An alternative bijection consists of disjoint alternating cycles.
    diff=weight[:,pairs].astype(float)
    diff-=np.diag(diff)[:,None]
    np.fill_diagonal(diff,np.inf)
    from scipy.sparse import csr_matrix
    r,c=np.where(np.isfinite(diff))
    adj=csr_matrix((diff[r,c],(r,c)),shape=diff.shape)
    dist,pred=floyd_warshall(adj,return_predecessors=True)
    cycle=dist.T+diff
    start,end=np.unravel_index(cycle.argmin(),cycle.shape)
    seq=[start]
    while seq[-1]!=end:
        seq.append(int(pred[end,seq[-1]]))
        assert len(seq)<=len(pairs)
    return cycle[start,end],seq

def run(path):
    source=json.loads(Path(__file__).with_name('ledger.json').read_text())
    features=np.load(path/'observations.npz')
    print('Motion errors',np.sum(features['h']!=[v[2] for v in source['old']]))
    print('Pickup errors',np.sum(features['m']!=[v[2] for v in source['new']]))
    for j,k in enumerate(('old','new')):
        pairs=features[k]
        animal=np.array([sorted(head).index(head[x[0]]) for x in source[k]])
        obj=np.array([sorted(prop).index(prop[x[1]]) for x in source[k]])
        print(k,'animal errors',sum(pairs//32!=animal),'object errors',sum(pairs%32!=obj))
        d=np.load(path/f'cost{j}.npy')
        cost,seq=first_cycle(d,pairs)
        print('Closest different allocation for frozen affinity scores',cost,seq)
        for i in seq:
            print(i,sorted(head)[pairs[i]//32],sorted(prop)[pairs[i]%32])
        alt=pairs.copy()
        alt[seq]=np.roll(pairs[seq],1)
        first=alt if j==0 else features['old']
        second=alt if j==1 else features['new']
        weights=np.empty(1024,int)
        weights[second]=2+features['m']
        print('Changed motion load',np.diff(weights[first]@features['h']))

if __name__=='__main__':run(Path(sys.argv[1]))
