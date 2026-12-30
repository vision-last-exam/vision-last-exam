"""Post-submission comparison of the single disputed amount on the public pages.
Usage: python difference.py TASK_ROOT answer.json
These are direct visual readings. They are not inferred by a recognizer.
"""
from pathlib import Path
import sys,csv,json,hashlib
from decimal import Decimal
from PIL import Image
t=Path(sys.argv[1]);a=t/'environment/assets';out=Path(__file__).resolve().parent
data=json.loads(Path(sys.argv[2]).read_text())
truth=json.loads((t/'tests/gt.json').read_text())
def entries(d):
    return {(f,p,j):v for f,p,items in d['postings'] for j,v in enumerate(items,1)}
def amount(d):
    return sum(x[0] for x in entries(d).values())
u,v=entries(truth),entries(data)
k=151,2,1
changed=[n for n in u if v.get(n)!=u[n]]
assert set(u)==set(v) and changed==[k] and u[k][1:]==v[k][1:]==[220]
proof=next(r for r in csv.DictReader((t/'authoring/evidence.tsv').open(),delimiter='\t') if r['stock_ids']=='220')
assert proof['GRI_records']=='K-240' and proof['GRI_folios']=='151'
# Visible in order on the sales record, in whole cents. The first line
# participates in the physical total only, outside this exercise's inventory.
original_charges=[14000,None,14437]
written_total=44625
unique=written_total-sum(i for i in original_charges if i is not None)
stock_15_reading=16188
sales_151_reading=16188
catalog=int(100*Decimal(proof['GRI_amounts']))
assert stock_15_reading==sales_151_reading==unique==catalog==u[k][0]
def residual(z):return written_total-sum([14000,z,14437])
assert residual(v[k][0])==6000 and residual(u[k][0])==0
assert residual(v[k][0])==amount(truth)-amount(data)
crops={}
for file,rect,name in [
 ('stock_15.webp',(255,1885,2974,2070),'item-220-row.png'),
 ('stock_15.webp',(2610,1896,2874,2067),'item-220-amount.png'),
 ('sales_151.jpg',(0,790,1647,1429),'folio-151-customer.png'),
 ('sales_151.jpg',(1056,962,1550,1391),'folio-151-arithmetic.png')]:
    with Image.open(a/file) as im:
        crop=im.crop(rect)
        crop.save(out/name)
        with Image.open(out/name) as z:assert im.crop(rect).tobytes()==z.tobytes()
    crops[name]={'source':file,'box_ltrb_exclusive':rect,'source_sha256':hashlib.sha256((a/file).read_bytes()).hexdigest()}
record=dict(note='Three posted charges share the written total. Only the last two are in scope. All amounts in cents.',
    discrepancy=k,catalog_entry=proof['GRI_records'],physical_total=written_total,other_lines=[14000,14437],
    implied_by_total=unique,read_stock=stock_15_reading,read_journal=sales_151_reading,independent_catalog=catalog,
    submitted=v[k][0],shortfall=residual(v[k][0]),submitted_total=amount(data),correct_total=amount(truth),
    graded_panel_total=unique+14437,graded_answer_panel=v[k][0]+v[151,2,2][0],crops=crops)
(out/'amount-proof.json').write_text(json.dumps(record,indent=2)+'\n')
print({k:v for k,v in record.items() if k!='crops'})
