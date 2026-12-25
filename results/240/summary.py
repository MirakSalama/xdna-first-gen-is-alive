from pathlib import Path
import json,statistics as st,csv,random
d=json.loads(Path('layer.json').read_text())
assert d['owner']==d['end'] and d['owner']['columns']==[1,2,3,4]
a,b=([x for x in d['samples'] if x['width']==w] for w in (8,4))
assert len(a)==len(b)==24 and len(set(x['digest'] for x in a))==3
assert all(x['digest']==y['digest'] and x['i']==y['i'] for x,y in zip(a,b))
out=[]
for w,r in ((8,a),(4,b)):
    med=st.median(x['wall'] for x in r)
    row=dict(width=w,wall=med/1e6,mad=st.median(abs(x['wall']-med) for x in r)/1e6)
    for k in ['pack','upload','kernel','read']:
        row[k]=st.median(sum(p[k] for p in x['parts']) for x in r)/1e6
    out.append(row)
    print(row)
s=[(x['wall']-y['wall'])/1e6 for x,y in zip(a,b)]
g=random.Random(240)
v=sorted(st.median(g.choices(s,k=24)) for _ in range(10000))
print('paired bootstrap',v[250],v[9749],sum(x>0 for x in s))
with open('summary.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=out[0])
    w.writeheader();w.writerows(out)
