# Variant C deterministic selection (protocol f60ff304...), metadata only.
import hashlib, json, os, pandas as pd
SEED='20261227C'
md=pd.read_csv('/tmp/hshen14_vle_coastcam/metadata_all.csv'); md['row_in_split']=md.groupby('split').cumcount()
d=md[(md.site=='unalakleet')&(md.camera=='c1')&md.local_solar_hour.between(9,15)&md.brightness.between(40,230)&md.hs_m.notna()&md.wmo_sea_state.isin([2,3,4])].copy()
EXCLUDE={'test/images/1790289000.Thu.Sep.24_22_30_00.GMT.2026.unalakleet.c1.snap.jpg'}  # C-A1: possible person at shoreline
d=d[~d.image.isin(EXCLUDE)]
clsmap={2:'SMOOTH',3:'SLIGHT',4:'MODERATE'}; d['cls']=d.wmo_sea_state.map(clsmap)
d['key']=[hashlib.sha256(f'{SEED}|{p}'.encode()).hexdigest() for p in d.image]; d['edate']=pd.to_datetime(d.date_utc).dt.date
Q=[]; log={}
for code in [2,3,4]:
    used={}; n=0; cap=1 if code in (2,3) else 2
    for _,r in d[(d.split=='test')&(d.wmo_sea_state==code)].sort_values('key').iterrows():
        if used.get(r.edate,0)>=cap: continue
        used[r.edate]=used.get(r.edate,0)+1; Q.append(r); n+=1
        if n==8: break
    log[f'queries_wmo{code}']=n
Q=pd.DataFrame(Q); qd=list(Q.edate.unique())
E=[]
for code in [2,3,4]:
    chosen=None
    for min_sep in [14,7,3,None]:
        wb=set(); arr=[]
        for _,r in d[(d.split=='train')&(d.wmo_sea_state==code)].sort_values('key').iterrows():
            if r.week_block in wb: continue
            if min_sep is not None and min(abs((r.edate-x).days) for x in qd)<min_sep: continue
            wb.add(r.week_block); arr.append(r)
            if len(arr)==3: break
        if len(arr)>=3: chosen=arr; log[f'exemplars_wmo{code}']={'n':3,'min_sep_days':min_sep}; break
    if chosen is None: log[f'exemplars_wmo{code}']={'n':len(arr),'min_sep_days':None}; chosen=arr
    E.extend(chosen)
E=pd.DataFrame(E); assert len(Q)==24 and len(E)==9,(len(Q),len(E))
E['item_id']=[f'E{i+1}' for i in range(len(E))]; E['bundle_rel']='exemplars/'+E.item_id+'_'+E.cls+'.jpg'
Q['okey']=[hashlib.sha256(f'orderC|{SEED}|{p}'.encode()).hexdigest() for p in Q.image]; Q=Q.sort_values('okey').reset_index(drop=True)
Q['item_id']=[f'Q{i+1:02d}' for i in range(len(Q))]; Q['bundle_rel']='queries/'+Q.item_id+'.jpg'
cols=['item_id','cls','wmo_sea_state','hs_m','split','row_in_split','image','time_utc','date_utc','local_solar_hour','week_block','brightness','bundle_rel']
os.makedirs('/tmp/hshen14_vle_coastcam/variant_c',exist_ok=True)
E[cols].to_csv('/tmp/hshen14_vle_coastcam/variant_c/exemplars_key.csv',index=False); Q[cols].to_csv('/tmp/hshen14_vle_coastcam/variant_c/queries_key.csv',index=False)
pd.concat([E.assign(role='exemplar'),Q.assign(role='query')],ignore_index=True).to_csv('/tmp/hshen14_vle_coastcam/variant_c/selection_all.csv',index=False)
print('LOG',json.dumps(log,default=str)); print('--- exemplars ---'); print(E[['item_id','cls','wmo_sea_state','hs_m','time_utc','date_utc','week_block']].to_string(index=False)); print('--- queries ---'); print(Q[['item_id','cls','wmo_sea_state','hs_m','time_utc','date_utc','week_block']].to_string(index=False)); print('class counts',Q.cls.value_counts().to_dict(),'dates',Q.date_utc.nunique(),'weeks',Q.week_block.nunique())
