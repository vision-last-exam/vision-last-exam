import argparse,json,pathlib
p=argparse.ArgumentParser()
for k in ('gt','pred','reward','report'):p.add_argument('--'+k,required=True)
a=p.parse_args();gt=json.loads(pathlib.Path(a.gt).read_text())
def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise ValueError('duplicate key')
  d[k]=v
 return d
def compare(g,q):
 if type(g) is not type(q):raise ValueError('wrong type')
 if type(g) is dict:
  if set(q)!=set(g):raise ValueError('wrong keys')
  return sum(compare(g[k],q[k]) for k in g)
 if type(g) is str:return int(g==q)
 raise ValueError('unexpected schema')
total=compare(gt,gt);report={'passed':False,'matched':0,'total':total}
try:
 q=json.loads(pathlib.Path(a.pred).read_text(),object_pairs_hook=unique)
 report['matched']=compare(gt,q);report['passed']=report['matched']==total
except (OSError,ValueError,TypeError,KeyError) as e:report['error']=str(e)
pathlib.Path(a.reward).write_text(str(int(report['passed']))+'\n');pathlib.Path(a.report).write_text(json.dumps(report)+'\n');print(report)
