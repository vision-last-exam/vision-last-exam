"""Verify the stopped cutting record independently of the generator and optical solver."""
import json
from pathlib import Path
import sys

def certify(data):
    # Reconstruct physical pockets by sector expansion. Only a pair of matching
    # half cuts opens a full step. Collapse the two opposed positions.
    cells={}
    for k,part in enumerate(data['parts']):
        for i,slot in enumerate(part):
            cells[k%24*3+i%3,k//24*3+i//3]=set(slot)
    adj={}
    for (x,y),directions in cells.items():
        for m,dx,dy,r in [('R',1,0,'L'),('D',0,1,'U')]:
            nxt=(x+dx)%72,y+dy
            assert (m in directions)==(r in cells.get(nxt,set()))
        if x<36:
            f=directions.intersection(cells[x+36,y])
            adj[y*36+x]={q:36*(y+dy)+(x+dx)%36 for q,(dx,dy) in
                         {'R':(1,0),'L':(-1,0),'U':(0,-1),'D':(0,1)}.items() if q in f}
    openings=[(x,y) for (x,y),s in cells.items() if y==0 and 'U' in s]
    assert len(openings)==2 and openings[1][0]-openings[0][0]==36
    assert sum(len(p) for p in adj.values())==2*(len(adj)-1)+1
    # Flood backwards, independently of commanded stroke or generation tree.
    exit_node=openings[0][0]
    distance={exit_node:1}
    frontier={exit_node}
    while frontier:
        stage={}
        for v in frontier:
            for w in adj[v].values():
                if w>=0 and w not in distance:
                    stage[w]=distance[v]+1
        distance.update(stage)
        frontier=set(stage)
    assert len(distance)==len(adj)
    v=36*23
    assert distance[v]==len(data['stroke'])
    for i,s in enumerate(data['stroke']):
        assert distance[v]==len(data['stroke'])-i
        v=adj[v][s]
    assert v<0
    # The labelled lift to the full circumference has no alternate shortest
    # stroke: every edge at a quotient vertex has just one direction label.
    print('Paired pockets, open edges, moves',len(adj), len(adj)-1, len(data['stroke']))

if __name__=='__main__':
    record=json.loads(Path(sys.argv[1]).read_text())
    certify(record)
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(json.dumps({'moves':record['stroke']})+'\n')
