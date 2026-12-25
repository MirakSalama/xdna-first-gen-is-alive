import statistics as st,json,random
from pathlib import Path
d=json.loads(Path('stream.json').read_text())
a,b=([x for x in d['samples'] if x['width']==w] for w in (8,4))
assert len(set(x['digest'] for x in a))==24
assert [(x['digest'],x['i'],x['epoch']) for x in a]==[(x['digest'],x['i'],x['epoch']) for x in b]
def med(a):return st.median(x['wall'] for x in a)/1e6
def mad(a):return st.median(abs(x['wall']/1e6-med(a)) for x in a)
assert len(a)==len(b)==72
pairs=[(x['wall']-y['wall'])/1e6 for x,y in zip(a,b)]
g=random.Random(2381)
v=sorted(st.median(g.choices(pairs,k=72)) for _ in range(10000))
res=dict(ms=[med(a),med(b)],mad_ms=[mad(a),mad(b)],saved_pct=100*(1-med(b)/med(a)),paired_ms=[v[250],v[9749]],pass_gate=med(b)<=.9*med(a) and v[250]>0,epochs=[[med(x[i:i+24]) for x in [a,b]] for i in [0,24,48]])
Path('decision.json').write_text(json.dumps(res,indent=1))
print(res)
