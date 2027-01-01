import importlib.util,json,tempfile,unittest
from pathlib import Path
base=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('e',base/'tests/evaluate.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e);g=base/'tests/gt.json';gt=json.loads(g.read_text());
class Verify(unittest.TestCase):
 def check(self,s,reward):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'p.json'
   if s is not None:p.write_text(s)
   r=e.grade(g,p);self.assertEqual(r['reward'],reward);return r
 def test_valid(self):self.assertEqual(self.check(json.dumps(gt),1)['correct'],4)
 def test_malformed(self):
  for s in [None,'','not json','null','[]','{}','{"viscosity_mpa_s":null}','{"viscosity_mpa_s":{"50":1}}','{"viscosity_mpa_s":{"50":true,"75":15,"125":13,"175":12}}','{"viscosity_mpa_s":{"50":NaN,"75":15,"125":13,"175":12}}','{"viscosity_mpa_s":{"50":Infinity,"75":15,"125":13,"175":12}}','{"viscosity_mpa_s":{"50":17,"50":18,"75":15,"125":13,"175":12}}','{"viscosity_mpa_s":{" 50":17,"75":15,"125":13,"175":12}}','{"viscosity_mpa_s":{"50":"17","75":15,"125":13,"175":12}}','{"viscosity_mpa_s":{"50":-1,"75":15,"125":13,"175":12}}']:
   with self.subTest(s=s):self.assertFalse(self.check(s,0)['valid'])
 def test_boundary(self):
  for k,t in e.TOLS.items():
   for sign in [1,-1]:
    x=json.loads(json.dumps(gt));x['viscosity_mpa_s'][k]+=sign*t;self.check(json.dumps(x),1)
    x['viscosity_mpa_s'][k]+=sign*1e-6;self.check(json.dumps(x),0)
 def test_constants(self):
  for c in [1,3.5,5,10,13,14,15,17,20,50,100]:self.check(json.dumps({'viscosity_mpa_s':{k:c for k in e.KEYS}}),0)
if __name__=='__main__':unittest.main(verbosity=2)
