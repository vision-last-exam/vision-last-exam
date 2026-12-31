"""Read the public sheet only. Return each exposure's 180-degree correction flag."""
from restore import *
raw=scan(sys.argv[1])
links=recover(raw)
tiles,numbers=pieces(raw,links)
grid,pair=solve(tables(tiles),0)
pred=refine(grid,pair)
relative={i+1:r for i,j,r,_ in links}
flags=[None]*512
rows=[]
for row in pred:
 line=[]
 for pose in row:
  a,b=map(int,numbers[pose%K])
  flags[a-1]=int(pose//K)%2
  flags[b-1]=flags[a-1]^relative[a]
  line.append([a,b] if pose//K<2 else [b,a])
 rows.append(line)
print(json.dumps(dict(register=rows,flip=flags)))
