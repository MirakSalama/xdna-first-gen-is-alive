# SPDX-License-Identifier: MIT
from device import *
def require(backend,present):
    need(backend=='xrt' and present,'Only Phoenix XRT supported. No fallback.')
def inputs(case):
    a=(np.arange(64).reshape(8,8)*7%23-11).astype('i1')
    b=(np.arange(64).reshape(8,8)*5%17-8).astype('i1')
    if case==0:b=np.eye(8,dtype='i1')
    if case==2:a[:,1]+=3
    return a,b
def cpu(a,b):
    return [[sum(int(x)*int(y) for x,y in zip(row,col)) for col in b.T] for row in a]
def worker():
    t=time.perf_counter_ns()
    job=Job('product',[128,256])
    setup=time.perf_counter_ns()-t
    report=dict(owner=owner(1),setup_ns=setup,cases=[],runs=[])
    for i in range(31):
        case=0 if not i else 1+(i%2)
        a,b=inputs(case)
        expected=cpu(a,b)
        start=time.perf_counter_ns()
        job.upload(np.stack([a,b]))
        dt=job.launch()
        c=job.read().view('<i4').reshape(8,8)
        wall=time.perf_counter_ns()-start
        need(c.tobytes()==np.array(expected,dtype='<i4').tobytes(),'Incorrect output')
        report['runs'].append(dict(case=case,kernel_ns=dt,wall_ns=wall))
        if i<3:report['cases'].append(dict(id=case,A=a.tolist(),B=b.tolist(),cpu=expected,npu=c.tolist()))
    need(report['cases'][1]['npu']!=report['cases'][2]['npu'],'Stale result')
    report['owner_end']=owner(1)
    Path('product.json').write_text(json.dumps(report))
    print('Full signed product for case 1:')
    for row in report['cases'][2]['npu']:print(*row)
    print('31/31 exact. First wall us, warm median us:',report['runs'][0]['wall_ns']/1000,np.median([x['wall_ns'] for x in report['runs'][1:]])/1000)
if __name__=='__main__':
    if sys.argv[1:]==['worker']:finish(worker)
    else:
        for item in [('cpu',True),('xrt',False)]:
            try:require(*item)
            except RuntimeError:continue
            raise AssertionError('Failed negative control')
        require(sys.argv[1] if len(sys.argv)>1 else 'xrt',True)
        files=json.loads(Path('build.json').read_text())
        need(all(sha(k)==v for k,v in files.items()),'Rebuild after changes')
        guarded([*files,'check.py','device.py'],worker,'product')
        print('PASS. Idle, Performance unchanged. Negative controls simulated.')
