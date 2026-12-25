# SPDX-License-Identifier: MIT
from pathlib import Path
import numpy as np
import hashlib,shutil,json,os
from aie import iron
from aie.iron import Worker,Program,Runtime,TaskGroup,ObjectFifo,In,Out,CompileTime
from aie.iron.device import Tile,NPU1Col1
from aie.iron.kernel import ExternalFunction
from aie.utils import config
iron.set_current_device(NPU1Col1())
a=np.ndarray[(128,),np.dtype[np.int8]]
b=np.ndarray[(64,),np.dtype[np.int32]]
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
tag='xrt234'+sha('product.cc')[:12]+sha(__file__)[:12]
@iron.jit(tag=tag)
def graph(x:In,y:Out,*,tag:CompileTime[str]):
    fn=ExternalFunction('product',source_file=str(Path('product.cc').resolve()),arg_types=[a,b],include_dirs=[config.cxx_header_path()],compile_flags=['-O3'])
    src=ObjectFifo(a,name='src',depth=2)
    dst=ObjectFifo(b,name='dst',depth=2)
    def worker(s,d,f):
        a0=s.acquire(1)
        b0=d.acquire(1)
        f(a0,b0)
        s.release(1)
        d.release(1)
    def seq(x,y,s,d):
        group=TaskGroup()
        d.drain(y,group=group,wait=True)
        s.fill(x,group=group)
        group.finish()
    shim=Tile(0,0)
    w=Worker(worker,[src.cons(),dst.prod(),fn],tile=Tile(0,2))
    return Program(iron.get_current_device(),Runtime(seq,[a,b,src.prod(tile=shim),dst.cons(tile=shim)]),workers=[w]).resolve_program()
obj,cmd=graph.specialize(tag=tag).compilable.compile()
ml=(Path(obj).parent/'input_with_addresses.mlir').read_text()
assert ml.count('aie.core(')==1 and ml.count('aie.flow(')==2 and ml.count('aie.dma_bd(%arg')==2
for f,ext in [(obj,'.xclbin'),(cmd,'.bin')]:shutil.copyfile(f,'product'+ext)
Path('build.json').write_text(json.dumps({f:sha(f) for f in ['product.cc','build.py','product.xclbin','product.bin']},indent=1))
print('One compute tile, two host DMA descriptors')
