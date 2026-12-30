"""Recover the four mechanical settings by projection pruning then full fit."""
from itertools import product
from collections import Counter

def programs(stations):
    m = len(stations[0])
    def rolls(line):
        for a,d in product(range(m),(-1,1)):
            yield (a,d),tuple(line[(-a-d*t)%m] for t in range(m))
    return [[((0,1),tuple(stations[0][-t] for t in range(m)))]] + [
        list(rolls(line)) for line in stations[1:]]

def fits(stations,plates,columns=(0,1,2,3,4),slack=0):
    ps=programs(stations)
    targets=[Counter(tuple(row[i] for i in columns[:k]) for row in plates)
             for k in range(1,len(columns)+1)]
    def walk(k,out,rows):
        if k==len(columns):
            yield out
            return
        for choice,col in ps[columns[k]]:
            arr=[r+(x,) for r,x in zip(rows,col)]
            if sum((Counter(arr)-targets[k]).values())<=slack:
                yield from walk(k+1,out+[choice],arr)
    yield from walk(0,[],[()]*len(plates))
