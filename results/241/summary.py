"""Rebuild from the completed offline replay. CPU vs NPU by paired clip and round."""
from statistics import median as med
import csv,json
from pathlib import Path
d=json.loads(Path('trial.json').read_text())
sensor=[list(map(int,x)) for x in csv.reader(open('trial.csv')) if x]
s=d['samples']
assert d['idle'] and len(s)==51 and d['cols']==['1, 2, 3, 4']
assert len({(x['kind'],x['clip'],x['busy'],x['it']) for x in s})==51
def pair(z):
    m=med(z)
    return round(m,5),round(med([abs(v-m) for v in z]),5)
def cond(k,b,i=None):
    return sorted([x for x in s if x['kind']==k and x['busy']==b and (i is None or x['clip']==i)],key=lambda x:(x['it'],x['clip']))
for x in s:
    assert 0<=x['start']<x['end']<=len(sensor)
    if x['busy']:
        assert (x['gpu']['tokens'],x['gpu']['prompt'])==(2048,18)
        if x['kind']:assert x['lag_ms']/1000+x['gpu']['ttft_ms']/1000<x['external_s']<x['gpu']['seconds']
    if x['kind']:assert x['seconds']<=x['external_s']
print('distinct GPU digests',len({x['gpu']['answer'] for x in s if x['busy']}))
with open('summary.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['worker','busy','clip','n','external_s','mad_s','cpu_s','cpu_mad','errors','words','rss_mib','peak_mib','ttft_ms','ttft_mad','tps','tps_mad','util_pct','util_mad','gpu_mib'])
    for b in (False,True):
        for i in [None,0,1,2,3]:
            a,c=cond('cpu',b,i),cond('npu',b,i)
            assert len(a)==len(c)==(12 if i is None else 3)
            for u,v in zip(a,c):
                assert all(u[j]==v[j] for j in ['it','clip','pieces','words'])
            for k in (['cpu','npu',None] if b and i is None else ['cpu','npu']):
                g=cond(k,b,i)
                def col(fn):return [fn(x) for x in g]
                w=[k or 'RTX only',int(b),i if i is not None else 'all',len(g)]
                w+=[*pair(col(lambda x:x['external_s'])),*pair(col(lambda x:x['cpu_s'])),sum(col(lambda x:x['errors'])),sum(col(lambda x:x['words'])),round(med(col(lambda x:x['rss']))/2**20,2),round(max(col(lambda x:x['peak']))/2**20,2)] if k else ['']*8
                for j in ['ttft_ms','tps']:
                    w+=list(pair(col(lambda x:x['gpu'][j]))) if b else ['','']
                def frames(j):return col(lambda x:med([r[j] for r in sensor[x['start']:x['end']]]))
                w+=[*pair(frames(0)),med(frames(1))]
                out.writerow(w)
                if i is None:print(*w)
            print(int(b),i,'wins',sum(u['external_s']>v['external_s'] for u,v in zip(a,c)),'text matches',sum(u['digest']==v['digest'] for u,v in zip(a,c)))
