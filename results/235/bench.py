# SPDX-License-Identifier: MIT
from device import *
import statistics as stats
T=time.perf_counter_ns
def dataset(n,seed):
    g=np.random.default_rng(seed)
    a=g.integers(-7,8,(4,2048),dtype='i1')
    b=g.integers(-8,8,(2048,n),dtype='i1')
    return a,b,a.astype('i4')@b.astype('i4')
def pack(a,b,t,width,r):
    k=64*1//width
    n=b.shape[1]
    lanes=t//4
    q=np.zeros((t,16384),dtype='i1')
    q[:,:8192]=a.reshape(4,-1,k).transpose(1,0,2).reshape(-1)
    q[:,8192]=r
    m=b.reshape(2048//k,k,n//8,8).transpose(2,0,1,3).reshape(n//8,-1)
    if width==4:
        z=m.astype('u1')
        m=((z[:,::2]&15)|(z[:,1::2]<<4)).view('i1')
    w=width*2048
    tail=m.reshape(lanes,-1,4,w)
    head=q.reshape(lanes,4,-1,w).transpose(0,2,1,3)
    return np.concatenate((head,tail),axis=1).reshape(-1)
def unpack(y):return y.view('<i4').reshape(-1,4,8).transpose(1,0,2).reshape(4,-1)
def prefix(n,width,t):return f'n{n}-w{width}/'+('sixteen' if t==16 else 'twenty')
def worker(n,t,out):
    jobs={};results={'samples':[]}
    a,b,c=dataset(n,235)
    for width in [8,4]:
        p=prefix(n,width,t)
        size=16384*t+2048*n*width//8
        j=Job(p,[size,n*16])
        jobs[width]=j
        results[str(width)]=dict(owner=owner(t//4),input=size,output=n*16)
        a0,b0,c0=dataset(n,135)
        packet=pack(a0,b0,t,width,1)
        j.upload(packet)
        j.launch()
        y=unpack(j.read())
        need(np.array_equal(y,c0),'Control mismatch: '+str((y[0,:8],c0[0,:8])))
        print('verified control',n,t,width,flush=True)
    for i in range(12):
        for r in [1,8,64,120]:
            for width in ([4,8] if i%2 else [8,4]):
                j=jobs[width]
                t0=T();packet=pack(a,b,t,width,r);t1=T()
                j.upload(packet);t2=T()
                dt=j.launch();t3=T()
                y=unpack(j.read());t4=T()
                need(np.array_equal(y,c*r),'Integer mismatch')
                row=dict(width=width,reuse=r,round=i,pack=t1-t0,upload=t2-t1,kernel=dt,read=t4-t3,wall=t4-t0,output=hashlib.sha256(y.tobytes()).hexdigest())
                results['samples'].append(row)
    results['end']=owner(t//4)
    Path(out+'.json').write_text(json.dumps(results))
    print('exact',n,t,len(results['samples']),flush=True)
if __name__=='__main__':
    n,t,i=map(int,sys.argv[-3:])
    out=f'trial-{n}-{t}-{i}'
    if sys.argv[1]=='worker':finish(lambda:worker(n,t,out))
    else:
        names=['device.py','bench.py','stream.cc']
        for width in (8,4):
            base=prefix(n,width,t)
            names.extend([base+'.xclbin',base+'.bin'])
            d=Path(base).parent
            assert sha(d/'stream.cc')==sha('stream.cc')
            if t==20:
                proof=json.loads((d/'verified.json').read_text())
                assert len(proof['cores'])==20 and all(sha(d/k)==v for k,v in proof['sha256'].items())
            else:
                folder=Path(os.environ['NPU_CACHE_HOME'])/d/(d/'16.log').read_text().split()[-1]
                assert sha(folder/'final.xclbin')==sha(base+'.xclbin') and sha(folder/'insts.bin')==sha(base+'.bin')
        guarded(names,worker,out)
