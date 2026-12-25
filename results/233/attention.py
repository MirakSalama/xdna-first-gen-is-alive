from device import *
from fixture import data,pack,decode,score,independent,bf
import fused_tiled_layout as layout
def audit(name,r,c,u):
    log=Path(name+'.log')
    if not log.exists():log=Path('lut%d.log'%r)
    d=Path(os.environ['NPU_CACHE_HOME'])/log.read_text().strip().splitlines()[-1]
    assert sha(d/'final.xclbin')==sha(name+'.xclbin') and sha(d/'insts.bin')==sha(name+'.bin')
    ml=(d/'input_with_addresses.mlir').read_text()
    routes=re.findall(r'aie.flow\((.*?)\)',ml)
    assert ml.count('aie.core(')==r*c
    assert len(routes)==(3 if r==1 else 3*r+3)*c
    for i in range(c):
        for j in range(2,2+r):
            assert sum(f'%tile_{i}_{j},' in x for x in routes)==3
        assert sum(f'%shim_noc_tile_{i}_0,' in x for x in routes)==3
    bds=re.findall(r'aie.dma_bd\(%arg(\d+) : memref<\d+xbf16> offset = (\d+) len = (\d+)',ml)
    n=u//c*16384
    assert sorted(tuple(map(int,b)) for b in bds)==[(i,j*n,n) for i in range(3) for j in range(c)],bds
    return dict(shim=bds,bd_count=ml.count('aie.dma_bd('),routes=routes,scheduled_bytes=u*98304)
def check(out,refs,r):
    vals=[score(decode(a,r),ref) for a,ref in zip(out.view(bf).reshape(-1,16384),refs,strict=True)]
    return min(x for x,y in vals),max(y for x,y in vals)
def run():
    rng=np.random.default_rng(4321)
    jobs={}
    for r,c,u in arms:
        name=f'r{r}c{c}u{u}'
        if label=="small":rng=np.random.default_rng(4321)
        ctrl=np.random.default_rng(1234)
        job=Job(name,[32768*u]*3)
        rec=dict(samples_ns=[],end_to_end_ns=[],owner=owner(4),gates=[])
        for gate in range(2):
            batch=[data(rng if gate else ctrl) for _ in range(u)]
            refs=[layout.reference(*x) for x in batch]
            inputs=[np.stack(t) for t in zip(*(pack(*x,r) for x in batch))]
            job.upload(*inputs)
            job.launch()
            out=job.read()
            cos,err=check(out,refs,r)
            rec['gates'].append(dict(worst_cos=cos,max_abs=err,sha=hashlib.sha256(out).hexdigest()))
        assert rec['gates'][0]['sha']!=rec['gates'][1]['sha']
        jobs[name]=(job,batch,r,refs,inputs,rec)
        print(name,rec['gates'][-1],flush=True)
    print('interleave',flush=True)
    for i in range(60):
        for name,(job,batch,r,refs,inputs,rec) in jobs.items():
            rec['samples_ns'].append(job.launch())
    print('wall',flush=True)
    for j in range(3):
        for name,(job,batch,r,refs,inputs,rec) in jobs.items():
            t=time.perf_counter_ns()
            job.upload(*(np.stack(tensors) for tensors in zip(*(pack(*x,r) for x in batch))))
            job.launch()
            out=job.read()
            decoded=[decode(a,r) for a in out.view(bf).reshape(-1,16384)]
            rec['end_to_end_ns'].append(time.perf_counter_ns()-t)
            check(out,refs,r)
    report={}
    for name,(job,batch,r,refs,inputs,rec) in jobs.items():
        rec['owner_end']=owner(4)
        p=np.percentile(rec['samples_ns'],[5,50,95])
        rec.update(p5_med_p95_us=(p/1000).tolist(),peer_Gops=len(batch)*2097152/p[1],wall_med_ms=np.median(rec['end_to_end_ns'])/1e6)
        report[name]=rec
        print(name,round(rec['peer_Gops'],3),round(rec['wall_med_ms'],3))
    Path(label+'.json').write_text(json.dumps(report,indent=1))
label=sys.argv[-1]
arms=[(r,1,4) for r in (1,2,4)] if label=='small' else [(1,4,256)]+[(4,c,c*256) for c in range(1,5)]
ctrl=np.random.default_rng(1234)
if sys.argv[1]=='worker':finish(run)
else:
    names=['device.py','fixture.py','attention.py','design.py','attn_fused_tile.cc','fused_tiled_layout.py']
    routes={}
    for r,c,u in arms:
        name=f'r{r}c{c}u{u}'
        routes[name]=audit(name,r,c,u)
        names.extend([name+'.xclbin',name+'.bin'])
    Path(label+'.routes.json').write_text(json.dumps(routes,indent=1))
    if sys.argv[1]!='audit':guarded(names,run,label)
