import csv, json, statistics as s
from pathlib import Path
p=Path(__file__).resolve().parent
def read(i):return json.loads((p/f'{i}.json').read_text())
assert __debug__
for x in read(227).values():
 assert abs(s.median(sum(x['raw_ms'],[]))-x['ms'])<1e-6
with (p/'228.csv').open() as f:
 a={(r['device'],r['operation']):float(r['sustained']) for r in csv.DictReader(f)}
for d in ['NPU16','NPU20']:assert abs(a[d,'i4_once']/a[d,'i8_once']-2)<.01
x=read(229)
assert x['tried']==36 and x['matched']==0 and [sum(c['exact']) for c in x['comparisons']]==[0,2]
for r in read(230).values():
 a,b,c,d=r['medians_us']
 assert r['exact'] and not (b<=a*.98 and c<=d*.98)
for i in (231,232):
 rows=read(i)['passes']
 assert all(r['exact'] for r in rows)
 for n in (16,20):
  for v in ([231] if i==231 else [231,232]):
   m=[r['median_us'] for r in rows if r['tiles']==n and r.get('variant',231)==v]
   assert len(m)==2
   print(i,v,n,round(s.mean(m),4),'us')
assert len(read('rc12')['completed'])==9
print('Archived summaries agree. No inference performed.')
