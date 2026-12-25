"""Check exported measurements. No runtime, vendor files, models or network required."""
import csv,json,statistics as stats
from pathlib import Path
root=Path(__file__).resolve().parent
def load(file):
 with (root/file).open(encoding='utf-8-sig',newline='') as f:
  return list(csv.DictReader(f))
assert __debug__, 'Assertions required'
for name in ['instruct','smol']:
 rows=load('242/'+name+'.csv')
 assert len(rows)==36
 for cached in ('True','False'):
  def wall(arm):
   return [float(r['wall']) for r in rows if r['arm']==arm and r['cached']==cached]
  a=wall('baseline');b=wall('pipeline')
  assert len(a)==len(b)==6
  print(name,cached,round(100*(stats.median(b)/stats.median(a)-1),2),sum(y<x for x,y in zip(a,b)))
  if name=='instruct':assert all(y<x for x,y in zip(a,b))
client=load('243/client.csv')
assert len(client)==28
for rec in load('243/comparison.csv'):
 group=[r for r in client if all(r[k]==rec[k] for k in ('model','case','arm'))]
 assert len(group)==int(rec['n'])
 for field in ('engine_first','first','wall','ready','peak','tps','reuse','chunks'):
  vals=[float(r[field]) for r in group]
  mid=stats.median(vals)
  assert abs(float(rec[field])-mid)<1e-6
  if field in ('first','wall'):
   assert abs(float(rec[field+'_mad'])-stats.median(abs(v-mid) for v in vals))<1e-6
   assert abs(float(rec[field+'_max'])-max(vals))<1e-6
for case in ('short','follow'):
 for i in range(4):
  row={r['arm']:r for r in client if r['route']==str(i) and r['case']==case}
  assert len(row)==3 and len({r['reuse'] for r in row.values()})==1
  assert float(row['live']['first'])<float(row['pair']['first'])
  assert int(row['live']['reuse'])==(0 if case=='short' else 52)
  if case=='short':assert len(row['live']['arrivals'].split())==7
  assert all(r['retry']=='False' for r in row.values())
for model in ('q','l'):
 records=[r for r in load('243/quality.csv') if r['model']==model]
 for arm in (['rc','pair','live','cpu','rtx'] if model=='q' else ['rc','live']):
  rows=[r for r in records if r['arm']==arm]
  assert len(rows)==8
  for r in rows:
   base=next(t for t in records if t['case']==r['case'] and t['arm']=='rc')
   assert all(r[k]==base[k] for k in ('tokens','raw','eos','delivered'))
   for field in ('raw','delivered'):
    assert int(r[field+'_pass'])==int(r[field].strip().casefold()==r['expected'].casefold())
  print(model,arm,*[sum(int(r[k+'_pass']) for r in rows) for k in ('raw','delivered')])
gate=json.loads((root/'243/weight-gate.json').read_text())
assert gate['outside_signed_nibble']==26402901 and gate['weights']==31457280 and not gate['int4_exact']
print('242 and 243 evidence passed')
