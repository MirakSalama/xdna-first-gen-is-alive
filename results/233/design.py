"""Windows IRON 1.4.3 adaptation of Tiberiu Rezus's MIT Sec.13 layout. See LICENSE.upstream."""
import os,sys,shutil,hashlib,json
from pathlib import Path
import numpy as np
from ml_dtypes import bfloat16
from aie import iron
from aie.iron import ObjectFifo,Program,Runtime,Worker,In,Out,CompileTime,TaskGroup
from aie.iron.device import NPU1,Tile
from aie.iron.kernel import ExternalFunction
from aie.iron.controlflow import range_
from aie.helpers.taplib import TensorAccessPattern
from aie.utils import config
r,c,u=map(int,sys.argv[1:])
assert r in (1,2,4) and 1<=c<=4 and u%c==0
name=f'r{r}c{c}u{u}'
iron.set_current_device(NPU1())
src=Path('attn_fused_tile.cc').resolve()
def ty(n):return np.ndarray[(n,),np.dtype[bfloat16]]
tag='f233'+name+hashlib.sha256(Path(__file__).read_bytes()+src.read_bytes()).hexdigest()[:10]
@iron.jit(version=tag)
def graph(a:In,b:In,d:Out,*,version:CompileTime[str]):
    fn=ExternalFunction('attn_fused_tile_bf16',source_file=str(src),arg_types=[ty(1024),ty(16384),ty(1024)],include_dirs=[config.cxx_header_path(),str(Path(os.environ['MLIR_AIE_INSTALL_DIR'])/'aie_runtime_lib/AIE2')],compile_flags=['-O3'])
    workers=[];qs=[];kvs=[];cs=[]
    def body(kv,q,o,f):
        for _ in range_(u//c):
            k=kv.acquire(1)
            for _ in range_(16//r):
                x=q.acquire(1)
                y=o.acquire(1)
                f(x,k,y)
                q.release(1)
                o.release(1)
            kv.release(1)
    for col in range(c):
        mem=Tile(col,1);shim=Tile(col,0)
        k=ObjectFifo(ty(16384),name=f'kv{col}',depth=1)
        q=ObjectFifo(ty(1024*r),name=f'q{col}',depth=2)
        out=ObjectFifo(ty(1024*r),name=f'c{col}',depth=2)
        qs.append(q.prod(tile=shim));kvs.append(k.prod(tile=shim));cs.append(out.cons(tile=shim))
        if r>1:
            off=[i*1024 for i in range(r)]
            k=k.cons().forward(tile=mem,obj_type=ty(16384),depth=1,name=f'bcast{col}')
            qr=q.cons().split(off,tile=mem,obj_types=[ty(1024)]*r,depths=[2]*r,names=[f'in{col}_{i}' for i in range(r)])
            cr=out.prod().join(off,tile=mem,obj_types=[ty(1024)]*r,depths=[2]*r,names=[f'out{col}_{i}' for i in range(r)])
        else:qr,cr=[q],[out]
        for j in range(r):
            workers.append(Worker(body,[k.cons(),qr[j].cons(),cr[j].prod(),fn],tile=Tile(col,2+j),stack_size=16384))
    def seq(Q,K,C,qp,kp,cp):
        g=TaskGroup()
        for i in range(c):
            def access(n):return TensorAccessPattern((u*16384,),i*(u//c)*16384,[1,1,(u//c)*16384//n,n],[0,0,n,1])
            cp[i].drain(C,tap=access(1024*r),group=g,wait=True)
            kp[i].fill(K,tap=access(16384),group=g)
            qp[i].fill(Q,tap=access(1024*r),group=g)
        g.finish()
    return Program(iron.get_current_device(),Runtime(seq,[ty(u*16384)]*3+[qs,kvs,cs]),workers=workers).resolve_program()
obj,cmd=graph.specialize(version=tag).compilable.compile()
print(Path(obj).parent.name)
for f,ext in [(obj,'.xclbin'),(cmd,'.bin')]:shutil.copyfile(f,name+ext)

