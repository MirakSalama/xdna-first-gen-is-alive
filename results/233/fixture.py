"""Synthetic BF16 fixtures. The peer's reference and layout come from the MIT source alongside this file."""
import json,sys,hashlib
import numpy as np
from ml_dtypes import bfloat16 as bf
import fused_tiled_layout as f
def data(rng):
    return [(rng.standard_normal((n,128))*.3).astype(bf).astype('f') for n in [128,64,64]]
def pack(q,k,v,r):
    a=f.pack_q(q).reshape(r,16//r,1024).transpose(1,0,2)
    return a.astype(bf).reshape(-1),f.pack_kv(k,v).astype(bf)
def decode(c,r):
    return f.unpack_ctx(c.reshape(16//r,r,1024).transpose(1,0,2).reshape(16,1024)).astype('f')
def independent(q,k,v):
    # Direct row-major float64 reference with max subtraction.
    z=q.astype('d')@k.T
    p=np.exp(z-z.max(axis=1,keepdims=True))
    return (p/p.sum(1,keepdims=True))@v
def score(actual,expected):
    assert np.isfinite(actual).all()
    x,y=actual.ravel(),expected.ravel()
    cos=float(x@y/(np.linalg.norm(x)*np.linalg.norm(y)))
    assert cos>.99,cos
    return cos,float(abs(actual-expected).max())
if __name__=='__main__':
    assert __debug__
    records=[]
    for seed,n in [(1234,1024),(4321,2816)]:
        rng=np.random.default_rng(seed);seen=set();err=0
        for u in range(n):
            q,k,v=data(rng)
            ref=f.reference(q,k,v)
            diff=float(abs(independent(q,k,v)-ref).max())
            assert diff<1e-5
            err=max(err,diff)
            for r in [1,2,4]:
                a,b=pack(q,k,v,r)
                assert a.nbytes==b.nbytes==32768 and np.array_equal(decode(a,r),q)
                kt=b[:8192].reshape(16,8,8,8).transpose(1,3,0,2).reshape(64,128)
                vv=b[8192:].reshape(8,16,8,8).transpose(0,2,1,3).reshape(64,128)
                assert np.array_equal(kt,k) and np.array_equal(vv,v)
                if r==4:assert np.array_equal(a,f.pack_funnel_q(q).ravel())
                tags=np.repeat(np.arange(16,dtype='i4')+u*16,1024).reshape(16,1024)
                wire=tags.reshape(r,16//r,1024).transpose(1,0,2)
                for j in range(r):
                    assert np.array_equal(wire[:,j,0],np.arange(16//r)+u*16+j*16//r)
                assert np.array_equal(decode(wire,r)[:,0],np.repeat(tags[:,0],8))
            seen.add(hashlib.sha256(b.tobytes()).digest())
        assert len(seen)==n
        records.append(dict(seed=seed,units=n,uniqueKV=len(seen),rows=[1,2,4],max_error=err))
    print(json.dumps(records,indent=1))
