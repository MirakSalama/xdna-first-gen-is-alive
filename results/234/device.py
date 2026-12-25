"""Windows Phoenix direct XRT experiment guard. No CPU execution provider."""
import ctypes,hashlib,importlib.metadata,json,os,re,subprocess,sys,time
from pathlib import Path
import numpy as np
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def smi(report):
    exe=Path(os.environ['SystemRoot'])/'System32/AMD/xrt-smi.exe'
    need(exe.is_file(),'Missing AMD xrt-smi. No fallback.')
    return subprocess.check_output([str(exe),'examine','--report',report],text=True,timeout=15)
def power():
    ac=ctypes.create_string_buffer(12)
    need(ctypes.windll.kernel32.GetSystemPowerStatus(ac) and ac.raw[0]==1,'AC required')
    info=smi('platform')
    need(re.search(r'Power Mode\s*:\s*Performance',info) and re.search(r'Total Columns\s*:\s*5\b',info),'Require Performance and five available Phoenix columns')
    return 'Performance'
def idle():
    need('No hardware contexts running' in smi('aie-partitions'),'Device busy or missing. No fallback.')
def check(names):
    need(__debug__,'Checks require normal Python mode')
    idle()
    mode=power()
    host=smi('host')
    need('NPU Phoenix' in host,'Expected Phoenix NPU')
    def field(name):return re.search(r'^\s*'+name+r'\s*:\s*(\S+)',host,re.M)[1]
    record=dict(xrt=field('Version'),hash=field('Hash'),driver=field('NPU Driver Version'),firmware=field('NPU Firmware Version'),mode=mode,columns=5,files={str(f):sha(f) for f in names},packages={k:importlib.metadata.version(k) for k in ['mlir-aie','llvm-aie','numpy','ml_dtypes']})
    import pyxrt as x
    record['pyxrt']=sha(x.__file__)
    return record
def owner(n):
    a=smi('aie-partitions')
    groups=re.findall(r'Columns:\s*\[([0-9, ]+)\]',a)
    need(len(groups)==1 and re.search(r'\|\s*'+str(os.getpid())+r'\s*\|',a),'XRT PID mismatch or contention')
    cols=list(map(int,groups[0].split(',')))
    need(len(set(cols))==n and len(cols)==n,'Unexpected partition')
    return dict(pid=os.getpid(),columns=cols,mode=power())
def finish(fn):
    # XRT handles must survive Python interpreter teardown on this build.
    import traceback
    try:
        fn()
        status=0
    except BaseException:
        traceback.print_exc()
        status=1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(status)
live=[]
class Job:
    def __init__(self,name,sizes):
        import pyxrt as x
        live.append(self)
        self.x=x
        self.dev=x.device(0)
        need('Phoenix' in self.dev.get_info(x.xrt_info_device.name),'No Phoenix device')
        self.image=x.xclbin(name+'.xclbin')
        self.dev.register_xclbin(self.image)
        self.ctx=x.hw_context(self.dev,self.image.get_uuid())
        self.k=x.kernel(self.ctx,'MLIR_AIE')
        code=Path(name+'.bin').read_bytes()
        self.n=len(code)
        self.ins=x.bo(self.dev,self.n,x.bo.cacheable,self.k.group_id(1))
        self.ins.write(code,0)
        self.to=x.xclBOSyncDirection.XCL_BO_SYNC_BO_TO_DEVICE
        self.ins.sync(self.to,self.n,0)
        self.sizes=sizes
        self.b=[x.bo(self.dev,n,x.bo.host_only,0) for n in sizes]
        self.a=[np.frombuffer(b.map(),np.uint8,count=n) for b,n in zip(self.b,sizes)]
    def upload(self,*inputs):
        need(len(inputs)==len(self.b)-1,'Argument count')
        for i,v in enumerate(inputs):
            self.a[i][:]=np.ascontiguousarray(v).view('u1').reshape(-1)
            self.b[i].sync(self.to,self.sizes[i],0)
    def launch(self):
        t=time.perf_counter_ns()
        run=self.k(3,self.ins,self.n,*self.b)
        state=run.wait(10000)
        dt=time.perf_counter_ns()-t
        need(state==self.x.ert_cmd_state.ERT_CMD_STATE_COMPLETED,str(state))
        return dt
    def read(self):
        self.b[-1].sync(self.x.xclBOSyncDirection.XCL_BO_SYNC_BO_FROM_DEVICE,self.sizes[-1],0)
        return self.a[-1].copy()
def guarded(names,worker,out):
    env=check(names)
    Path(out+'.env.json').write_text(json.dumps(env,indent=2))
    try:
        subprocess.run([sys.executable,'-B',sys.argv[0],'worker',*sys.argv[1:]],check=True,timeout=300)
    finally:
        idle()
        need(power()==env['mode'],'Power changed')
        Path(out+'.idle.json').write_text(json.dumps(dict(idle=True,mode=env['mode'])))
