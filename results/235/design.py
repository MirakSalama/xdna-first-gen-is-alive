import os,sys,shutil,hashlib,json,re
from pathlib import Path
import numpy as np
from aie import iron
from aie.iron import ObjectFifo,Program,Runtime,Worker,In,Out,CompileTime,TaskGroup,Buffer
from aie.iron.device import NPU1,Tile
from aie.iron.kernel import ExternalFunction
from aie.iron.controlflow import range_
from aie.helpers.taplib import TensorAccessPattern
from aie.utils import config
width,N=map(int,sys.argv[1:3])
assert width in (4,8) and N in (640,7680)
iron.set_current_device(NPU1())
src=Path('stream.cc').resolve()
def ty(n,t=np.int8):return np.ndarray[(n,),np.dtype[t]]
def build(name,cols,shift,lanes):
    b=2048*width
    rows=N//(lanes*32)
    assert N==rows*lanes*32
    stride=4*(b*rows+16384)
    tag='s235'+str(width)+str(N)+name+hashlib.sha256(Path(__file__).read_bytes()+src.read_bytes()).hexdigest()[:10]
    @iron.jit(tag=tag)
    def graph(a:In,d:Out,*,tag:CompileTime[str]):
        fn=ExternalFunction('stream',source_file=str(src),arg_types=[ty(16384),ty(b),ty(32,np.int32)],include_dirs=[config.cxx_header_path()],compile_flags=['-O3','-DWIDTH='+str(width)])
        workers=[];ps=[];cs=[]
        def body(s,d,ab,f):
            for i in range_(16384//b):
                block=s.acquire(1)
                for j in range_(b):ab[i*b+j]=block[j]
                s.release(1)
            for _ in range_(rows):
                x=s.acquire(1)
                y=d.acquire(1)
                f(ab,x,y)
                s.release(1)
                d.release(1)
        for col in cols:
            x=col-shift
            m=Tile(x,1);p=Tile(max(1,col)-shift if lanes==5 else x,0)
            f=ObjectFifo(ty(b*4),name=f'weights{col}',depth=2)
            out=ObjectFifo(ty(128,np.int32),name=f'out{col}',depth=2)
            ps.append(f.prod(tile=p));cs.append(None if lanes==5 and col==0 else out.cons(tile=p))
            if lanes==5 and col==0:
                f=f.cons().forward(tile=Tile(1,1),depth=1,name='in_relay')
                inner=ObjectFifo(ty(128,np.int32),name='inner',depth=2)
                routed=inner.cons().forward(tile=Tile(1,1),depth=1,name='out_relay')
                cs[-1]=routed.cons(tile=p)
                out=inner
            srcs=f.cons().split([j*b for j in range(4)],tile=m,obj_types=[ty(b)]*4,depths=[1]*4,names=[f'w{col}_{j}' for j in range(4)])
            sinks=out.prod().join([j*32 for j in range(4)],tile=m,obj_types=[ty(32,np.int32)]*4,depths=[2]*4,names=[f'y{col}_{j}' for j in range(4)])
            for j in range(4):
                workers.append(Worker(body,[srcs[j].cons(),sinks[j].prod(),Buffer(ty(16384)),fn],tile=Tile(x,2+j),stack_size=2048))
        def seq(a,d,ps,cs):
            g=TaskGroup()
            for i,col in enumerate(cols):
                def tap(n):return TensorAccessPattern((lanes*n,),col*n,[1,1,1,n],[0,0,0,1])
                cs[i].drain(d,tap=tap(rows*128),group=g,wait=True)
                ps[i].fill(a,tap=tap(stride),group=g)
            g.finish()
        return Program(iron.get_current_device(),Runtime(seq,[ty(stride*lanes),ty(N*4,np.int32),ps,cs]),workers=workers).resolve_program()
    obj,cmd=graph.specialize(tag=tag).compilable.compile()
    ml=(Path(obj).parent/'input_with_addresses.mlir').read_text()
    assert ml.count('aie.core(')==4*len(cols)
    assert ml.count('aie.flow(')==10*len(cols)+2*int(lanes==5 and 0 in cols)
    assert ml.count('aie.dma_bd(%arg')==2*len(cols)
    if lanes==4:
        shutil.copyfile(obj,'sixteen.xclbin');shutil.copyfile(cmd,'sixteen.bin')
    print(name,Path(obj).parent.name,flush=True)
    return str(Path(obj).parent)
if sys.argv[-1]=='16':build('sixteen',[0,1,2,3],0,4)
else:
    paths={'left':build('west',[0,1],0,5),'right':build('east',[2,3,4],2,5)}
    Path('twenty-sections.json').write_text(json.dumps(paths))
