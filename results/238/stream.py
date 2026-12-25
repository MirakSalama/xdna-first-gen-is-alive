"""Confirm only the streamed host-cache case across a 24-layer working set."""
from run import *
def worker():
    n=7680
    g=np.random.default_rng(2381)
    order=random.Random(2381)
    d=dict(seed=2381,start=memory(),gate='>=10% lower total at median, positive paired lower bound, all exact',unit='ns',cold=[],samples=[])
    jobs={w:Job(str(src/prefix(n,w,16)),[262144+n*2048*w//8,n*16]) for w in (4,8)}
    d['owner']=owner(4)
    banks=[]
    for i in range(24):
        b=g.integers(-8,8,(2048,n),dtype='i1')
        cache={}
        for w in ([4,8] if i%2 else [8,4]):
            t=T();p=packet(n,w);emit(p,b,w)
            d['cold'].append(dict(layer=i,width=w,pack=T()-t))
            cache[w]=p
        a=g.integers(-7,8,(4,2048),dtype='i1')
        banks.append((a,cache,np.einsum('ik,kj->ij',a,b,dtype=np.int32)))
    d['ready']=memory()
    for epoch in [-1,0,1,2]:
        odds=[0,1]*12
        order.shuffle(odds)
        for i,(a,cache,expected) in enumerate(banks):
            if epoch<0 and i==4:break
            for w in ([4,8] if odds[i] else [8,4]):
                j=jobs[w]
                t=T();p=cache[w];header(p,a,w,1);t1=T()
                j.upload(p);t2=T();kernel=j.launch();t3=T()
                y=unpack(j.read());t4=T()
                assert np.array_equal(y,expected)
                if epoch>=0:d['samples'].append(dict(epoch=epoch,i=i,width=w,pack=t1-t,upload=t2-t1,kernel=kernel,read=t4-t3,wall=t4-t,digest=hashlib.sha256(y.tobytes()).hexdigest()))
    d['end']=owner(4);d['memory']=memory()
    assert d['owner']==d['end']
    Path('stream.json').write_text(json.dumps(d,indent=1))
    print('144 exact')
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':finish(worker)
    else:
        pin=json.loads((src/'trial-7680-16-0.env.json').read_text())
        for f,h in pin['files'].items():assert sha(src/f)==h
        guarded(['stream.py','run.py','pack.rs','pack.dll',*[str(src/f) for f in pin['files']]],None,'stream')
