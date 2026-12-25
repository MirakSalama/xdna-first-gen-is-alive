"""Offline demo and matched trial. Stock 237 bundle. Never records audio."""
from pathlib import Path
import os,sys,hashlib,json,time,subprocess as sp,ctypes as ct,wave,re,secrets,socket
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from contextlib import contextmanager,ExitStack
here=Path.cwd()
old=here.parent/'237_dictation'
sys.path.insert(0,str(old))
from test import platform,idle,smi,distance,sha,model,exe
from time import perf_counter as T
bundle=old/'private-bundle'
clips=json.loads(Path('voices.json').read_text())['clips']
server=exe.parent/'llama-server.exe'
cuda=here.parent/'026_tensorrt_rtx/bench-deps/nvidia/cu13/bin/x86_64'
def memory():
    a=(ct.c_uint64*10)()
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(a),80)
    return dict(rss=a[2],peak=a[1])
def worker(kind):
    import numpy as np
    from dictate_input import CpuDictation,NpuDictation
    from apps.npu_dictate.chunker import Chunker,SR
    global e  # Keep the engine alive through the worker exit, as in 237.
    e=CpuDictation(bundle,bundle/'encoder-model.int8.onnx') if kind=='cpu' else NpuDictation(bundle)
    xs=[]
    for i,row in enumerate(clips):
        p=Path(f'sample{i}.wav')
        assert sha(p)==row['sha']
        with wave.open(str(p)) as s:
            assert (s.getframerate(),s.getsampwidth(),s.getnchannels())==(SR,2,1)
            xs.append(np.frombuffer(s.readframes(s.getnframes()),'<i2').astype('f')/32768)
    e.transcribe([np.zeros(SR,'f')])
    if kind=='cpu':assert e.model.enc.get_providers()==['CPUExecutionProvider']
    print(json.dumps(dict(kind=kind,pid=os.getpid(),**memory())),flush=True)
    for msg in sys.stdin:
        i=int(msg)
        if i<0:break
        t=T();c=time.process_time()
        ch=Chunker(max_seconds=10)
        pieces=ch.push(xs[i])+ch.finish()
        text,_=e.transcribe(pieces)
        wall=T()-t;cpu=time.process_time()-c
        errors,words=distance(clips[i]['ref'],text)
        print(json.dumps(dict(seconds=wall,cpu_s=cpu,pieces=len(pieces),errors=errors,words=words,digest=hashlib.sha256(text.encode()).hexdigest(),**memory())),flush=True)

def stop(p):
    if p.poll() is None:p.terminate()
    try:p.wait(8)
    except sp.TimeoutExpired:p.kill();p.wait(5)

@contextmanager
def speech(kind):
    p=sp.Popen([sys.executable,'-B',__file__,kind],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    try:
        meta=json.loads(p.stdout.readline())
        assert meta['pid']==p.pid and meta['kind']==kind
        yield p,meta
        p.stdin.write('-1\n');p.stdin.flush()
        code=p.wait(15)
        assert code==0,(kind,code)
        meta['exit']=code
    finally:stop(p)
def receive(p,t):
    row=json.loads(p.stdout.readline())
    row['external_s']=T()-t
    return row
def confirm(pid):
    s=smi('aie-partitions')
    assert re.search(r'\|\s*'+str(pid)+r'\s*\|',s)
    cols=re.findall(r'Columns:\s*\[([\d, ]+)\]',s)
    assert len(cols)==1 and list(map(int,cols[0].split(',')))==[1,2,3,4]
    return cols
@contextmanager
def inference():
    key=secrets.token_hex(24)
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    args=[str(server),'-lv','4','--offline','--host','127.0.0.1','--port',str(port),'--no-webui','--no-slots','--no-cache-prompt','--cache-ram','0','-np','1','-dev','CUDA0','-m',str(model),'-ngl','99','-c','4096']
    env=dict(os.environ,LLAMA_API_KEY=key,PATH=str(cuda)+';'+os.environ['PATH'])
    with open(tag+'.server.log','w') as log:
        proc=sp.Popen(args,stdout=log,stderr=log,env=env)
        headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}
        try:
            for _ in range(120):
                assert proc.poll() is None,'Server stopped'
                c=HTTPConnection('127.0.0.1',port,timeout=3)
                try:
                    c.request('GET','/health',headers=headers)
                    if c.getresponse().status==200:break
                except OSError:pass
                finally:c.close()
                time.sleep(.15)
            else:raise RuntimeError('No ready server')
            msg=Path(tag+'.server.log').read_text(errors='replace')
            assert re.search('offloaded 25/25 layers',msg) and 'RTX 4050' in msg
            def generate(count):
                c=HTTPConnection('127.0.0.1',port,timeout=25)
                body=json.dumps(dict(prompt='Explain a proof of the infinitude of primes using a contradiction, step by step.',stream=True,cache_prompt=False,temperature=0,seed=237,n_predict=count,ignore_eos=True))
                h=hashlib.sha256();first=None;last=None
                try:
                    t=T();c.request('POST','/completion',body,headers)
                    r=c.getresponse();assert r.status==200,r.status
                    timings=None
                    for line in r:
                        if not line.startswith(b'data: ') or b'[DONE]' in line:continue
                        event=json.loads(line[6:])
                        if event.get('content'):
                            last=T()
                            if first is None:first=last
                            h.update(event['content'].encode())
                        if event.get('stop'):
                            timings=event['timings'];break
                    assert timings and timings['predicted_n']==count and first and last>first,timings
                    return dict(ttft_ms=(first-t)*1000,tps=timings['predicted_per_second'],tokens=count,seconds=T()-t,answer=h.hexdigest(),prompt=timings['prompt_n'])
                finally:c.close()
            generate(32)
            yield generate
        finally:stop(proc)

@contextmanager
def sampling():
    with open(tag+'.csv','w') as f:
        p=sp.Popen(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits','-lms','100'],stdout=f)
        try:
            time.sleep(.4)
            def offset():
                assert p.poll() is None
                return len(Path(tag+'.csv').read_bytes().splitlines())
            assert offset()>0
            yield offset
        finally:stop(p)

def measure():
    idle();hw=platform()
    pins=json.loads((old/'pins.json').read_text(encoding='utf-8-sig'))
    assert len(pins)==12 and all(sha(bundle/x['File'])==x['Hash'].lower() for x in pins)
    before=json.loads((old/'npu.json').read_text())
    assert before['driver']==hw and sha(model)==before['sha'][model.name]
    files=[server,here/'run.py',here/'voices.json',old/'test.py',here.parent/'dictate_input.py',here.parent/'parakeet_pipeline.py',here.parents[1]/'apps/npu_dictate/npu_runtime.py',here.parents[1]/'apps/npu_dictate/chunker.py',model,server.parent/'ggml-cuda.dll',cuda/'cudart64_13.dll',cuda/'cublas64_13.dll']
    d=dict(hw=hw,pins=sha(old/'pins.json'),files={f.name:sha(f) for f in files},samples=[])
    assert all(d['files'][k]==v for k,v in before['cuda_sha'].items())
    assert all(d['files'][f.name]==before['sha'][f.name] for f in files[4:8])
    try:
        bench(d)
    finally:
        idle();assert platform()==hw
        d['idle']=True
        Path(tag+'.json').write_text(json.dumps(d,indent=1))

def bench(d):
    with ExitStack() as stack:
        ps={};d['workers']={}
        for k in ['cpu','npu']:
            idle()
            ps[k],d['workers'][k]=stack.enter_context(speech(k))
        d['cols']=confirm(ps['npu'].pid)
        generate=stack.enter_context(inference())
        offset=stack.enter_context(sampling())
        pool=stack.enter_context(ThreadPoolExecutor(max_workers=1))
        def trial(kind,i,busy,it):
            r=dict(kind=kind,clip=i,busy=busy,it=it,start=offset())
            if kind:
                p=ps[kind]
                t=T();p.stdin.write(str(i)+'\n');p.stdin.flush()
                future=pool.submit(receive,p,t)
            if busy:
                if kind:r['lag_ms']=(T()-t)*1000
                r['gpu']=generate(2048)
            if kind:
                r.update(future.result(timeout=30))
                if busy:assert r['external_s']<r['gpu']['seconds'] and r['external_s']>r['gpu']['ttft_ms']/1000
            r['end']=offset()
            if it>=0:
                d['samples'].append(r)
                Path(tag+'.json').write_text(json.dumps(d,indent=1))
                if tag=='demo':print(kind,i,busy,r.get('external_s'),r.get('errors'),r.get('gpu',{}).get('tps'),flush=True)
        for k in ps:trial(k,0,False,-1)
        for it in range(3 if tag=='trial' else 1):
            trial(None,None,True,it)
            for i in ([0,3,1,2] if tag=='trial' else [1]):
                for busy in ([False,True] if (it+i)%2==0 else [True,False]):
                    for k in (['cpu','npu'] if (it+i+busy)%2==0 else ['npu','cpu']):trial(k,i,busy,it)
                    if busy:time.sleep(1)
            assert confirm(ps['npu'].pid)==d['cols']
            print('block',it,'complete',flush=True)


if __name__=='__main__':
    assert __debug__
    tag=sys.argv[1]
    if tag in ('cpu','npu'):
        try:worker(tag)
        except BaseException:
            import traceback
            traceback.print_exc();sys.stderr.flush();os._exit(1)
        os._exit(0)
    else:
        assert tag in ('demo','trial')
        try:measure()
        finally:idle()
