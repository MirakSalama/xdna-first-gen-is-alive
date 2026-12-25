"""235 follow-up. Run from this folder after building the Rust DLL with AVX2 and BMI2 available."""
import os,sys,json,ctypes as ct,hashlib,statistics as st,time,random,platform
from pathlib import Path
import numpy as np
src=Path(os.getenv('X235','../235_streamed'))
sys.path.insert(0,str(src.resolve()))
from bench import pack,unpack,prefix
from device import Job,owner,sha,guarded,finish
T=time.perf_counter_ns
native=ct.CDLL(str(Path('pack.dll').resolve())).weights
native.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_size_t,ct.c_size_t]
native.restype=None

def memory():
    # PROCESS_MEMORY_COUNTERS (64-bit Windows)
    data=(ct.c_uint64*10)()
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(data),80)
    return dict(rss=data[2],peak=data[1])

def header(p,a,w,r):
    h=p.reshape(4,-1)[:,:65536].reshape(4,4,16384)
    act=a.reshape(4,-1,64//w).transpose(1,0,2).reshape(-1)
    if w==4:
        part=h.reshape(4,2,4,8192)
        part[:,0]=act
        part[:,1,:,0]=r
    else:
        h[:,:,:8192]=act
        h[:,:,8192]=r

def transpose(p,b,w,tmp):
    src=b.reshape(2048,-1,8).transpose(1,0,2)
    dst=p.reshape(4,-1)[:,65536:].reshape(4,-1,2048,w)
    if w==8:
        dst[:]=src.reshape(dst.shape)
    else:
        dst=dst.view('u1')
        lo=src[:,:,::2].reshape(dst.shape).view('u1')
        hi=src[:,:,1::2].reshape(dst.shape).view('u1')
        np.bitwise_and(lo,15,out=dst)
        np.left_shift(hi,4,out=tmp)
        np.bitwise_or(dst,tmp,out=dst)

def packet(n,w):return np.zeros(262144+2048*n*w//8,'i1')
def emit(p,b,w):native(b.ctypes.data,p.ctypes.data,b.shape[1],w)

def hosts(n,w,b,a):
    p=packet(n,w)
    tmp=np.empty((4,n//32,2048,4),'u1') if w==4 else None
    expected=pack(a,b,16,w,1)
    rows=[]
    for i in range(6):
        t=T()
        m=b.reshape(-1,64//w,n//8,8).transpose(2,0,1,3).reshape(n//8,-1)
        t1=T()
        if w==4:
            z=m.astype('u1')
            m=((z[:,::2]&15)|(z[:,1::2]<<4)).view('i1')
        t2=T()
        combined=packet(n,w)
        combined.reshape(4,-1)[:,65536:]=m.reshape(4,-1)
        header(combined,a,w,1)
        t3=T()
        transpose(p,b,w,tmp);header(p,a,w,1)
        t4=T()
        assert np.array_equal(combined,expected) and np.array_equal(p,expected)
        t5=T();emit(p,b,w);header(p,a,w,1);t6=T()
        assert np.array_equal(p,expected)
        if i:rows.append(dict(original_layout=t1-t,nibbles=t2-t1,assemble_proxy=t3-t2,numpy=t4-t3,rust=t6-t5))
    return rows

def run(n,host):
    gen=np.random.default_rng(238+n)
    order=random.Random(238)
    banks=[gen.integers(-8,8,(2048,n),dtype='i1') for _ in range(2)]
    methods=['original','numpy','rust','cached','mapped']
    d=dict(n=n,seed=238+n,unit='ns',setup={},samples=[],start=memory(),python=platform.python_version())
    a=gen.integers(-7,8,(4,2048),dtype='i1')
    if host:
        d['profile']={w:hosts(n,w,banks[0],a) for w in [4,8]}
        Path(f'host{n}.json').write_text(json.dumps(d,indent=1))
        print(n,{w:{k:round(st.median(x[k] for x in rows)/1e6,3) for k in rows[0]} for w,rows in d['profile'].items()})
        return
    jobs={}
    for w in (8,4):
        t=T()
        scratch=packet(n,w)
        tmp=np.empty((4,n//32,2048,4),'u1') if w==4 else None
        j=Job(str(src/prefix(n,w,16)),[scratch.size,n*16])
        setup=T()-t
        d['setup'][w]=dict(setup=setup,input_bytes=scratch.size,output_bytes=n*16,temp_bytes=0 if tmp is None else tmp.nbytes,banks=[])
        orig=(j.b[0],j.a[0])
        cache=[];maps=[]
        for b in banks:
            t=T();p=packet(n,w);emit(p,b,w);cold=T()-t
            assert np.array_equal(p.reshape(4,-1)[:,65536:],pack(a,b,16,w,1).reshape(4,-1)[:,65536:])
            cache.append(p)
            t=T()
            bo=j.x.bo(j.dev,p.size,j.x.bo.host_only,0)
            v=np.frombuffer(bo.map(),np.uint8,count=p.size)
            v[:]=p.view('u1')
            bo.sync(j.to,p.size,0)
            maps.append((bo,v))
            d['setup'][w]['banks'].append(dict(cold_pack=cold,bo_init=T()-t))
        jobs[w]=j,orig,scratch,tmp,cache,maps
    d['owner']=owner(4);d['allocated']=memory()
    # Distinct A every round. Alternate complete weight banks using an explicit immutable slot.
    for i in range(-2,12):
        slot=i%2
        b=banks[slot]
        a=gen.integers(-7,8,(4,2048),dtype='i1')
        expected=np.einsum('ik,kj->ij',a,b,dtype=np.int32)
        for r in (1,8,64,120):
            trial=methods.copy();order.shuffle(trial)
            for method in trial:
                for w in ([4,8] if (i//2+methods.index(method))%2 else [8,4]):
                    j,orig,scratch,tmp,cache,maps=jobs[w]
                    t=T()
                    j.b[0],j.a[0]=maps[slot] if method=='mapped' else orig
                    if method=='original':p=pack(a,b,16,w,r)
                    else:
                        p=scratch
                        if method=='numpy':transpose(p,b,w,tmp)
                        if method=='rust':emit(p,b,w)
                        if method=='cached':p=cache[slot]
                        if method=='mapped':p=j.a[0].view('i1')
                        header(p,a,w,r)
                    t1=T()
                    if method=='mapped':
                        for lane in range(4):j.b[0].sync(j.to,65536,lane*(p.size//4))
                    else:j.upload(p)
                    t2=T();kernel=j.launch();t3=T();out=unpack(j.read());t4=T()
                    assert np.array_equal(out,expected*r),(i,n,method,w,r)
                    if i>=0:d['samples'].append(dict(i=i,bank=slot,width=w,method=method,reuse=r,pack=t1-t,upload=t2-t1,kernel=kernel,read=t4-t3,wall=t4-t,digest=hashlib.sha256(out.tobytes()).hexdigest()))
    d['end']=owner(4);d['memory']=memory()
    assert d['owner']==d['end']
    Path(f'n{n}.json').write_text(json.dumps(d,indent=1))
    print(n,len(d['samples']),d['memory'])
    for method in methods:
        print(method,[round(st.median(x['wall'] for x in d['samples'] if x['width']==w and x['method']==method and x['reuse']==1)/1e6,4) for w in [8,4]])

if __name__=='__main__':
    assert __debug__
    n=int(sys.argv[-1])
    assert n in (640,7680)
    if sys.argv[1]=='host':run(n,True)
    elif sys.argv[1]=='worker':finish(lambda:run(n,False))
    else:
        pin=json.loads((src/f'trial-{n}-16-0.env.json').read_text())
        for f,h in pin['files'].items():assert sha(src/f)==h,f
        guarded(['run.py','pack.rs','pack.dll',*[str(src/f) for f in pin['files']]],None,'n'+str(n))
