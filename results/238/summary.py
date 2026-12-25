import csv,json,statistics as st,random
from pathlib import Path
def med(r,k):return st.median(x[k] for x in r)/1e6
def ci(pairs):
    g=random.Random(238)
    a=sorted(st.median(g.choices(pairs,k=len(pairs))) for _ in range(5000))
    return [a[125],a[4874]]
out=[]
for n in [640,7680]:
    d=json.loads(Path(f'n{n}.json').read_text())
    assert len(d['samples'])==480 and d['end']==d['owner']
    for reuse in [1,8,64,120]:
        r=[x for x in d['samples'] if x['reuse']==reuse]
        assert len(set(x['digest'] for x in r))==12
        for i in range(12):
            assert len(set(x['digest'] for x in r if x['i']==i))==1
        for name in ('original','numpy','rust','cached','mapped'):
            a,b=([x for x in r if x['method']==name and x['width']==w] for w in (8,4))
            pairs=[(x['wall']-y['wall'])/1e6 for x,y in zip(a,b,strict=True)]
            low,high=ci(pairs)
            pct=100*(med(b,'wall')/med(a,'wall')-1)
            if n==7680 and reuse==1:print(name,round(pct,2),[round(x,3) for x in (low,high)],sum(x>0 for x in pairs))
            for rows in (a,b):
                assert [x['i'] for x in rows]==list(range(12))
                v={k:med(rows,k) for k in ['pack','upload','kernel','read','wall']}
                v.update(mad=st.median(abs(x['wall']/1e6-v['wall']) for x in rows),change_pct=pct,paired_saved_low=low,paired_saved_high=high)
                out.append(dict(n=n,reuse=reuse,mode=name,bits=rows[0]['width'],**{k:round(t,6) for k,t in v.items()}))
    print(n,[(w,round(st.mean(b['cold_pack'] for b in x['banks'])/1e6,3),round(st.mean(b['bo_init'] for b in x['banks'])/1e6,3)) for w,x in d['setup'].items()])
with open('summary.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=out[0])
    wr.writeheader();wr.writerows(out)
