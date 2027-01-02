import argparse,json,math,stat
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
 ap=argparse.ArgumentParser(); ap.add_argument('--gt',type=Path,required=True);ap.add_argument('--pred',type=Path,required=True);ap.add_argument('--reward',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args(); res={'reward':0,'valid_format':False}
 try:
  gt=_strict_load(a.gt); p=_strict_load(a.pred);
  if type(p)is not dict or set(p)!={'passes'} or type(p['passes'])is not dict or set(p['passes'])!=set(gt['passes']): raise ValueError('keys')
  hits=0; rows={}
  for k,t in gt['passes'].items():
   r=p['passes'][k]
   if set(r)!={'direction','frame','spin_rps','speed_px_s'}: raise ValueError('fields')
   ok=(r['direction']==t['direction'] and type(r['frame'])is int and abs(r['frame']-t['frame'])<=2 and abs(float(r['spin_rps'])-t['spin_rps'])<=.8 and abs(float(r['speed_px_s'])-t['speed_px_s'])<=8)
   hits+=ok;rows[k]={'passed':bool(ok)}
  res={'reward':int(hits==len(gt['passes'])),'valid_format':True,'local_passes':hits,'per_query':rows}
 except Exception as e: res={'reward':0,'valid_format':False,'error':str(e)[:120]}
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(res));a.reward.write_text(str(res['reward']))
if __name__=='__main__':main()
