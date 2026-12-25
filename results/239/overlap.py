"""Ordered ping-pong. One XRT launch at a time. Pack next input on a separate host thread."""
from run import *
from concurrent.futures import ThreadPoolExecutor
def worker():
    x=[make(i) for i in (1234,4321)]
    gates=json.loads(Path('trial.json').read_text())['gates']
    job=Job(str(src/name),[B*32768]*3)
    out=dict(owner=owner(4),samples=[],unit='ns')
    # Two input pairs, one output. Never write a bank still in flight.
    pairs=[job.b[:2],[job.x.bo(job.dev,B*32768,job.x.bo.host_only,0) for _ in range(2)]]
    views=[[np.frombuffer(q.map(),dtype=bf,count=B*16384) for q in pair] for pair in pairs]
    y=np.empty((4,B,128,128),'f')
    def fill(i,slot):
        rust(x[slot],views[i%2])
    with ThreadPoolExecutor(max_workers=1) as pool:
        for it in range(-2,12):
            # Swap input associated with each buffer between rounds.
            slots=[(i+it)%2 for i in range(4)]
            for overlap in ([0,1] if it%2 else [1,0]):
                t=T()
                fill(0,slots[0])
                for i in range(4):
                    if i:
                        if overlap:future.result()
                        else:fill(i,slots[i])
                    job.b[:2]=pairs[i%2]
                    if overlap and i<3:future=pool.submit(fill,i+1,slots[i+1])
                    for j in range(2):job.b[j].sync(job.to,job.sizes[j],0)
                    job.launch()
                    job.b[-1].sync(job.x.xclBOSyncDirection.XCL_BO_SYNC_BO_FROM_DEVICE,job.sizes[-1],0)
                    native.decode(job.a[-1].ctypes.data,y[i].ctypes.data)
                dt=T()-t
                assert all(digest(y[i])==gates[slots[i]]['decoded'] for i in range(4))
                if it>=0:out['samples'].append(dict(i=it,overlap=overlap,total=dt,units=4096))
    out['end']=owner(4)
    assert out['end']==out['owner']
    Path('overlap.json').write_text(json.dumps(out,indent=1))
    print([st.median(s['total'] for s in out['samples'] if s['overlap']==k)/4e6 for k in (0,1)])
if __name__=='__main__':
    if len(sys.argv)>1:finish(worker)
    else:
        d=json.loads(Path('trial.env.json').read_text())
        assert all(sha(f)==h for f,h in d['files'].items())
        guarded(['overlap.py','trial.json',*d['files']],None,'overlap')
