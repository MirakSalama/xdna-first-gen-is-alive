from pathlib import Path
import json,statistics as st,csv
rows=[]
for name in ('trial','overlap'):
    d=json.loads(Path(name+'.json').read_text())
    assert d['owner']==d['end'] and json.loads(Path(name+'.idle.json').read_text())['idle']
    if name=='trial':
        assert len(d['gates'])==2 and all(r['min_cos']>.99 for r in d['gates'])
        for mode in ['original','batch','native','mapped']:
            a=[x for x in d['samples'] if x['mode']==mode]
            assert [x['i'] for x in a]==list(range(60))
            metrics={k:st.median(x[k] for x in a)/1e6 for k in ['pack','upload','kernel','read','unpack','wall']}
            metrics['mad']=st.median(abs(x['wall']/1e6-metrics['wall']) for x in a)
            rows.append(dict(mode=mode,**metrics))
    else:
        a,b=([x['total']/4e6 for x in d['samples'] if x['overlap']==i] for i in (0,1))
        assert len(a)==len(b)==12
        print('overlap wins',sum(y<x for x,y in zip(a,b)))
        for k,x in zip(['sequential4','overlap4'],[a,b]):
            t=st.median(x)
            rows.append(dict(mode=k,wall=t,mad=st.median(abs(y-t) for y in x)))
with open('summary.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0])
    w.writeheader();w.writerows(rows)
