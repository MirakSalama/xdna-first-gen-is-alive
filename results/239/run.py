"""Matched Windows 233 w16 protocol. All array dimensions fixed by that kernel."""
import os,json,sys,ctypes as ct,random,time,hashlib,statistics as st
from pathlib import Path
import numpy as np
src=Path(os.getenv('X233','../233_attention'))
sys.path.insert(0,str(src.resolve()))
from device import Job,sha,owner,guarded,finish
from fixture import pack,decode,bf,independent,data
T=time.perf_counter_ns
native=ct.CDLL(str(Path('blocks.dll').resolve()))
native.encode.argtypes=[ct.c_void_p]*5
native.decode.argtypes=[ct.c_void_p]*2
native.encode.restype=native.decode.restype=None
name='r4c4u1024'
B=1024
def digest(a):return hashlib.sha256(a).hexdigest()
def make(seed):
    g=np.random.default_rng(seed)
    if seed==4321:
        for _ in range(1792):data(g)
    x=[np.ascontiguousarray(a) for a in zip(*(data(g) for _ in range(B)))]
    assert all(a.shape==(B,r,128) and a.dtype==np.float32 and np.isfinite(a).all() and not (a.view('u4')&65535).any() for a,r in zip(x,(128,64,64)))
    return x
def original(x):
    return [np.stack(t) for t in zip(*(pack(*u,4) for u in zip(*x)))]
def layout(q,k,v):
    return (q.reshape(B,4,4,8,16,8).transpose(0,2,1,4,3,5),
            k.reshape(B,8,8,16,8).transpose(0,3,1,4,2),
            v.reshape(B,8,8,16,8).transpose(0,1,3,2,4))
def batch(x,out):
    a,b,c=layout(*x)
    out[0].reshape(a.shape)[:]=a
    kv=out[1].reshape(B,2,8192)
    kv[:,0].reshape(b.shape)[:]=b
    kv[:,1].reshape(c.shape)[:]=c
def extract(raw,out):
    out.reshape(B,4,4,8,16,8)[:]=raw.reshape(B,4,4,16,8,8).transpose(0,2,1,4,3,5)
def rust(x,out):
    native.encode(*(a.ctypes.data for a in (*x,*out)))
def buffers():return [np.empty((B,16384),dtype=bf) for _ in range(2)]
def profile():
    x=make(1234)
    expected=original(x);buf=buffers();samples=[]
    tmp=[np.empty(a.shape,dtype=bf) for a in x]
    for i in range(6):
        t=T()
        for a,b in zip(tmp,x):a[:]=b
        t1=T();batch(tmp,buf);t2=T()
        assert all(np.array_equal(a,b) for a,b in zip(buf,expected))
        t3=T();batch(x,buf);t4=T()
        assert all(np.array_equal(a,b) for a,b in zip(buf,expected))
        t5=T();rust(x,buf);t6=T()
        assert all(np.array_equal(a,b) for a,b in zip(buf,expected))
        if i:samples.append(dict(bf16=t1-t,layout=t2-t1,fused_numpy=t4-t3,fused_native=t6-t5))
    tagged=np.arange(B*128,dtype='u4').reshape(B,128,1)
    tags=np.broadcast_to(tagged,(B,128,128)).copy()
    wire=layout(tags,x[1],x[2])[0].copy()
    check=np.empty_like(tags);extract(wire,check)
    assert np.array_equal(tags,check)
    decoded=np.empty_like(x[0])
    native.decode(buf[0].ctypes.data,decoded.ctypes.data)
    assert np.array_equal(x[0],decoded)
    Path('host.json').write_text(json.dumps(samples,indent=1))
    print({k:st.median(s[k] for s in samples)/1e6 for k in samples[0]})
def run():
    x=[make(i) for i in (1234,4321)]
    expected=json.loads((src/'wide.json').read_text())[name]['gates']
    job=Job(str(src/name),[B*32768]*3)
    out=dict(owner=owner(4),gates=[],samples=[],unit='ns')
    buf=buffers()
    result=np.empty_like(x[0][0])
    views=[v.view(bf).reshape(B,-1) for v in job.a[:2]]
    modes=['original','batch','native','mapped']
    for slot,b in enumerate(x):
        original_input=original(b)
        reference=None
        for method in modes:
            if method=='original':v=original_input
            else:
                v=views if method=='mapped' else buf
                (batch if method=='batch' else rust)(b,v)
                assert all(np.array_equal(a,c) for a,c in zip(v,original_input))
            if method=='mapped':
                for i in range(2):job.b[i].sync(job.to,job.sizes[i],0)
            else:job.upload(*v)
            job.launch()
            raw=job.read()
            assert digest(raw)==expected[slot]['sha'],(slot,method,digest(raw))
            if reference is None:
                reference=np.stack([decode(a,4) for a in raw.view(bf).reshape(B,-1)])
                errors=[];cos=[]
                for c,u in zip(reference,zip(*b)):
                    ref=independent(*u)
                    errors.append(float(abs(c-ref).max()))
                    cos.append(float((c*ref).sum()/(np.linalg.norm(c.astype('d'))*np.linalg.norm(ref))))
                assert min(cos)>.99 and np.isfinite(reference).all()
                out['gates'].append(dict(raw=digest(raw),decoded=digest(reference),min_cos=min(cos),max_abs=max(errors)))
            extract(raw.view(bf),result)
            assert np.array_equal(reference,result)
            native.decode(raw.ctypes.data,result.ctypes.data)
            assert np.array_equal(reference,result)
    assert out['gates'][0]['decoded']!=out['gates'][1]['decoded']
    rng=random.Random(239)
    for it in range(60):
        slot=it%2
        b=x[slot]
        order=modes.copy();rng.shuffle(order)
        for mode in order:
            t=T()
            if mode=='original':v=original(b)
            else:
                v=views if mode=='mapped' else buf
                (batch if mode=='batch' else rust)(b,v)
            t1=T()
            if mode=='mapped':
                for i in range(2):job.b[i].sync(job.to,job.sizes[i],0)
            else:job.upload(*v)
            t2=T();kernel=job.launch();t3=T()
            if mode=='mapped':
                job.b[-1].sync(job.x.xclBOSyncDirection.XCL_BO_SYNC_BO_FROM_DEVICE,job.sizes[-1],0)
                raw=job.a[-1]
            else:raw=job.read()
            t4=T()
            if mode=='original':decoded=[decode(a,4) for a in raw.view(bf).reshape(B,-1)]
            elif mode=='batch':extract(raw.view(bf),result)
            else:native.decode(raw.ctypes.data,result.ctypes.data)
            t5=T()
            assert digest(raw)==out['gates'][slot]['raw']
            assert digest(np.stack(decoded) if mode=='original' else result)==out['gates'][slot]['decoded']
            out['samples'].append(dict(i=it,mode=mode,bank=slot,pack=t1-t,upload=t2-t1,kernel=kernel,read=t4-t3,unpack=t5-t4,wall=t5-t))
    out['end']=owner(4)
    assert out['end']==out['owner']
    Path('trial.json').write_text(json.dumps(out,indent=1))
    print(out['gates'])
    for m in modes:print(m,[round(st.median(a[k] for a in out['samples'] if a['mode']==m)/1e6,3) for k in ['pack','upload','kernel','read','unpack','wall']])
if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='host':profile()
    elif sys.argv[1]=='worker':finish(run)
    else:
        pin=json.loads((src/'wide.env.json').read_text())
        files=[p for p in pin['files'] if p.endswith(('.py','.cc')) or p.startswith(name)]
        assert all(sha(src/f)==pin['files'][f] for f in files)
        guarded(['run.py','blocks.rs','blocks.dll',*[str(src/f) for f in files]],None,'trial')

