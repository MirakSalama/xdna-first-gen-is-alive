"""Projection-only trial on the existing 229 LFM3 FFN plan and 193 fixture."""
from pathlib import Path
import sys,json,os,time,statistics as st,hashlib
sys.path.insert(0,str(Path(os.getenv('X238','../238_prepack')).resolve()))
from run import *
from ml_dtypes import bfloat16 as bf
def roundbf(v):return v.astype(bf).astype('f')
def rms(v,gamma):
    return roundbf(roundbf(v/np.sqrt((v*v).mean(axis=1,keepdims=True)+1e-5))*gamma)
def prepare():
    # Reconstruct offline inputs only. No host inference or runtime weights changed.
    path=Path(os.environ['LFM3_SAFE'])
    f=path.open('rb')
    d=json.loads(f.read(int.from_bytes(f.read(8),'little')))
    base=f.tell()
    metadata={}
    def load(key):
        v=d['model.layers.22.'+key+'.weight']
        assert v['dtype']=='BF16'
        i,j=v['data_offsets']
        f.seek(base+i)
        b=f.read(j-i)
        metadata[key]=hashlib.sha256(b).hexdigest()
        return np.frombuffer(b,dtype=bf).reshape(v['shape']).astype('f')
    fixture=Path(os.getenv('FIXTURE','../193_selective/data-20261217-102822/fixtures.npz'))
    plan=Path(os.getenv('PLAN','../229_layer_precision/data-20261222-113959/precision.json'))
    assert json.loads(plan.read_text())['ffn_bits'][22]==4
    with np.load(fixture,allow_pickle=False) as z:
        keys=sorted(k for k in z if k.startswith('L22T') and not k.endswith('_ref'))
        assert len(keys)==3
        raw,act=np.stack([z[k] for k in keys]).view(bf).reshape(3,2,2048).astype('f').transpose(1,0,2)
    x=rms(roundbf(raw+rms(act,load('post_operator_norm'))),load('ffn_norm'))
    shift=133-np.maximum(110,(abs(x).max(axis=1).astype(bf).view('u2')>>7).astype('i4'))
    a=np.clip(np.rint(np.ldexp(x,shift[:,None])),-128,127).astype('i1')
    out=dict(layer=22,keys=keys,matrices=metadata,source_bytes=path.stat().st_size,fixture=sha(fixture),plan=sha(plan),shifts=shift.tolist(),weights={},unit='ns',samples=[])
    assert len(set(r.tobytes() for r in a))==3
    ws={}
    for k in ('gate_proj','up_proj'):
        rows=load('feed_forward.'+k)
        assert rows.shape==(7680,2048)
        # Same symmetric per-output fit as 166 matrix4, selected in 229.
        t=T();peak=np.max(np.abs(rows),axis=1)
        scale=np.where(peak>0,peak*(.82/7),1.)
        for _ in range(3):
            q=np.clip(np.rint(rows/scale[:,None]),-8,7)
            denom=np.einsum('ij,ij->i',q,q)
            np.divide(np.einsum('ij,ij->i',rows,q),denom,out=scale,where=denom!=0)
        scales=scale.astype(bf);assert np.all(scales>0)
        weights=np.rint(rows/scales.astype('f')[:,None]).clip(-8,7).astype('i1')
        b=np.ascontiguousarray(weights.T)
        cache={}
        r=out['weights'][k]=dict(quant=T()-t,scale_bytes=scales.nbytes,scale_hash=hashlib.sha256(scales.tobytes()).hexdigest(),weight_hash=hashlib.sha256(b).hexdigest())
        for w in (4,8):
            t=T();p=packet(7680,w);emit(p,b,w)
            r[w]=dict(pack=T()-t,bytes=p.size)
            assert np.array_equal(p.reshape(4,-1)[:,65536:],pack(a[[0,1,2,0]],b,16,w,1).reshape(4,-1)[:,65536:])
            cache[w]=p
        # Independent int32 dot products. CPU timing excluded.
        ws[k]=cache,np.einsum('ik,kj->ij',a,b,dtype=np.int32)
    f.close()
    return a,ws,out
def worker():
    a,ws,d=prepare()
    jobs={};d['before']=memory()
    for w in (8,4):
        j=Job(str(src/prefix(7680,w,16)),[ws['gate_proj'][0][w].size,16*7680])
        jobs[w]=j
    d['owner']=owner(4)
    rng=random.Random(240)
    balance=[0,1]*12;rng.shuffle(balance)
    for i in range(-4,24):
        idx=[(i+t)%3 for t in range(4)]
        x=a[idx]
        for w in ([8,4] if balance[i] else [4,8]):
            j=jobs[w];details=[];outs=[]
            t0=T()
            for k,(cache,ref) in ws.items():
                t=T();p=cache[w];header(p,x,w,1);t1=T()
                j.upload(p);t2=T();kernel=j.launch();t3=T()
                y=unpack(j.read());t4=T()
                outs.append(y);details.append(dict(matrix=k,pack=t1-t,upload=t2-t1,kernel=kernel,read=t4-t3))
            wall=T()-t0
            for y,(_,ref) in zip(outs,ws.values()):assert np.array_equal(y,ref[idx])
            if i>=0:d['samples'].append(dict(i=i,width=w,wall=wall,parts=details,digest=hashlib.sha256(np.stack(outs)).hexdigest()))
    d['end']=owner(4);d['after']=memory()
    assert d['owner']==d['end']
    Path('layer.json').write_text(json.dumps(d,indent=1))
    for w in (8,4):
        a=[x['wall']/1e6 for x in d['samples'] if x['width']==w]
        m=st.median(a)
        print(w,m,st.median(abs(t-m) for t in a))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':finish(worker)
    else:
        root=Path(os.getenv('X238','../238_prepack'))
        assert json.loads((root/'decision.json').read_text())['pass_gate']
        pin=json.loads((root/'stream.env.json').read_text())
        for f,h in pin['files'].items():assert sha(root/f)==h,f
        guarded(['layer.py',*[str(root/f) for f in pin['files']]],None,'trial')
