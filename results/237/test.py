"""Run from this folder with the existing Phoenix AI runtime. No microphone or online calls."""
import json,sys,os,subprocess as sp,time,wave,hashlib,re,ctypes,traceback,statistics as st
from pathlib import Path
T=time.perf_counter
root=Path.cwd()
sys.path[:0]=[str(root.parent),str(root.parents[1])]
bundle=root/'private-bundle'
assets=root.parents[1]/'cache/024_voice'
exe=root.parent/'026_tensorrt_rtx/two-bit/llama-cuda/llama-completion.exe'
model=next((root.parents[2]/'Phoenix Core/qa/phase-c2').glob('*.gguf'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def smi(name):return sp.check_output([str(Path(os.environ['SystemRoot'])/'System32/AMD/xrt-smi.exe'),'examine','--report',name],timeout=10,text=True)
def platform():
    a=ctypes.create_string_buffer(12)
    assert ctypes.windll.kernel32.GetSystemPowerStatus(a) and a.raw[0]==1
    p=smi('platform')
    assert re.search(r'Power Mode\s*:\s*Performance',p) and re.search(r'Total Columns\s*:\s*5\b',p)
    h=smi('host')
    return {name:re.search(r'^\s*'+name+r'\s*:\s*(\S+)',h,re.M)[1] for name in ['Version','Hash','NPU Driver Version','NPU Firmware Version']}
def idle():assert 'No hardware contexts running' in smi('aie-partitions')
def status(kind):
    if kind=='cpu':
        idle()
        return engine.model.enc.get_providers()
    info=smi('aie-partitions')
    assert re.search(r'\|\s*'+str(os.getpid())+r'\s*\|',info)
    cols=re.findall(r'Columns:\s*\[([\d, ]+)\]',info)
    assert len(cols)==1 and cols[0]
    return dict(columns=cols,pid=os.getpid())
def distance(a,b):
    a,b=[re.findall('[a-z0-9]+',x.lower()) for x in [a,b]]
    v=list(range(len(b)+1))
    for i,x in enumerate(a):
        nxt=[i+1]
        for j,y in enumerate(b):nxt.append(min(nxt[-1]+1,v[j+1]+1,v[j]+(x!=y)))
        v=nxt
    return v[-1],len(a)
def one(kind):
    import numpy as np,onnxruntime as ort
    from dictate_input import CpuDictation,NpuDictation
    from apps.npu_dictate.chunker import Chunker,SR
    global engine
    engine=CpuDictation(bundle,bundle/'encoder-model.int8.onnx') if kind=='cpu' else NpuDictation(bundle)
    files=[]
    for n in (0,1):
        f=assets/f'clip{n}-continuous.wav'
        with wave.open(str(f)) as stream:
            assert (stream.getframerate(),stream.getsampwidth(),stream.getnchannels())==(SR,2,1)
            x=np.frombuffer(stream.readframes(stream.getnframes()),'<i2').astype('f')/32768
        files.append((x,f.with_suffix('.txt').read_text(encoding='utf-8-sig')))
    engine.transcribe([np.zeros(SR,'f')])
    backend=status(kind)
    if kind=='cpu':assert backend==['CPUExecutionProvider']
    print('ready',json.dumps(backend),flush=True)
    for line in sys.stdin:
        if line.strip()=='end':break
        n=int(line)
        x,ref=files[n]
        t=T();c=time.process_time()
        ch=Chunker(max_seconds=10)
        pieces=ch.push(x)+ch.finish()
        text,_=engine.transcribe(pieces)
        sec=T()-t;cpu=time.process_time()-c
        errors,count=distance(ref,text)
        print('result',json.dumps(dict(clip=n,seconds=sec,cpu_s=cpu,errors=errors,words=count,pieces=len(pieces),text_hash=hashlib.sha256(text.encode()).hexdigest())),flush=True)
    assert status(kind)==backend
    print('done',flush=True)
def run(kind):
    idle()
    h=platform()
    pins=json.loads(Path('pins.json').read_text(encoding='utf-8-sig'))
    assert len(pins)==12 and all(sha(bundle/p['File'])==p['Hash'].lower() for p in pins)
    files=[exe,model,*assets.glob('*-continuous.wav'),*assets.glob('*-continuous.txt'),root/'test.py',root.parent/'dictate_input.py',root.parent/'parakeet_pipeline.py',root.parents[1]/'apps/npu_dictate/npu_runtime.py',root.parents[1]/'apps/npu_dictate/chunker.py']
    log=dict(driver=h,sha={f.name:sha(f) for f in files},backend=kind,runs=[])
    Path(kind+'.pre.json').write_text(json.dumps(log))
    env=os.environ.copy()
    cuda=root.parent/'026_tensorrt_rtx/bench-deps/nvidia/cu13/bin/x86_64'
    env['PATH']=str(cuda)+';'+env['PATH']
    devices=sp.check_output([str(exe),'--list-devices'],stderr=sp.STDOUT,text=True,env=env)
    assert 'CUDA0: NVIDIA GeForce RTX 4050' in devices
    log['cuda_sha']={f.name:sha(f) for f in [exe.parent/'ggml-cuda.dll',cuda/'cudart64_13.dll',cuda/'cublas64_13.dll']}
    p=sp.Popen([sys.executable,'-B',__file__,kind],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    def recv(word):
        line=p.stdout.readline().strip()
        assert line.startswith(word),line[:100]
        return json.loads(line.split(' ',1)[1]) if ' ' in line else None
    try:
        log['owner']=recv('ready')
        print(kind,log['owner'],flush=True)
        for busy in (False,True):
            gpu=None
            try:
                if busy:
                    path=Path(kind+'.rtx.log')
                    with path.open('w') as err:
                        gpu=sp.Popen([str(exe),'-lv','4','-dev','CUDA0','-m',str(model),'-ngl','99','-c','4096','--temp','0','--seed','237','-n','3800','--ignore-eos','-no-cnv','--no-display-prompt','-p','Explain a proof of the infinitude of primes using a contradiction, step by step.'],stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=err,env=env)
                    limit=T()+25
                    while T()<limit and gpu.poll() is None:
                        msg=path.read_text(errors='replace')
                        if 'n_predict = 3800' in msg:break
                        time.sleep(.2)
                        if 'n_predict = 3800' in msg:break
                    assert gpu.poll() is None and re.search(r'offloaded (\d+)/\1 layers',msg) and 'CUDA0' in msg,msg[-400:]
                    time.sleep(.45)
                capture=Path(f'{kind}-{int(busy)}.csv')
                with capture.open('w') as f:
                    sensor=sp.Popen(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits','-lms','200'],stdout=f)
                    try:
                        for idx in (0,1,1,0,0,1):
                            t=T()
                            p.stdin.write(str(idx)+'\n');p.stdin.flush()
                            result=recv('result')
                            result.update(external_s=T()-t,rtx=busy)
                            assert not busy or gpu.poll() is None,'RTX ended before clip'
                            log['runs'].append(result)
                            Path(kind+'.json').write_text(json.dumps(log,indent=1))
                    finally:
                        if sensor.poll() is None:sensor.terminate()
                        sensor.wait()
                if busy:
                    assert gpu.wait(35)==0
                    log['gpu_exit']=0
                print(kind,busy,[(round(st.median(x[k] for x in log['runs'] if x['rtx']==busy),4)) for k in ['external_s','cpu_s']],flush=True)
            finally:
                if gpu and gpu.poll() is None:gpu.terminate();gpu.wait()
        p.stdin.write('end\n');p.stdin.flush();recv('done')
        assert p.wait(15)==0
    finally:
        if p.poll() is None:p.stdin.close();p.wait(20)
        idle();assert platform()==h
    log['idle']=True
    Path(kind+'.json').write_text(json.dumps(log,indent=1))
if __name__=='__main__':
    assert __debug__
    if len(sys.argv)==2:
        try:one(sys.argv[-1])
        except BaseException:traceback.print_exc();sys.stderr.flush();os._exit(1)
        os._exit(0)
    else:
        for k in sys.argv[2:]:run(k)
