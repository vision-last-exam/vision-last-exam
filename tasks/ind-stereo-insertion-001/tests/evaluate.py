import argparse,json
from pathlib import Path

def _pairs_no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out

def _reject_constant(value):
    raise ValueError("non-standard JSON constant")

def _bounded_int(value):
    if len(value.lstrip("-")) > 100:
        raise ValueError("integer too large")
    return int(value)

def _bounded_float(value):
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError("non-finite number")
    return number

def _strict_load(path):
    return json.loads(path.read_text(), object_pairs_hook=_pairs_no_duplicates, parse_constant=_reject_constant, parse_int=_bounded_int, parse_float=_bounded_float)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gt',type=Path,required=True);ap.add_argument('--pred',type=Path,required=True);ap.add_argument('--reward',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();res={'reward':0,'valid_format':False}
 try:
  g=_strict_load(a.gt);p=_strict_load(a.pred);
  if set(p)!={'trials'} or set(p['trials'])!=set(g['trials']):raise ValueError('keys')
  rows={};hits=0
  for k,t in g['trials'].items():
   r=p['trials'][k];ok=set(r)=={'hole','hand','contact_frame','depth_mm'} and r['hole']==t['hole'] and r['hand']==t['hand'] and type(r['contact_frame'])is int and abs(r['contact_frame']-t['contact_frame'])<=2 and abs(float(r['depth_mm'])-t['depth_mm'])<=3;hits+=ok;rows[k]={'passed':bool(ok)}
  res={'reward':int(hits==len(g['trials'])),'valid_format':True,'local_passes':hits,'per_query':rows}
 except Exception as e:res={'reward':0,'valid_format':False,'error':str(e)[:120]}
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(res));a.reward.write_text(str(res['reward']))
if __name__=='__main__':main()
