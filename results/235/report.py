import json,csv,statistics as s,math
from pathlib import Path
def med(rows,k):return s.median(x[k] for x in rows)
def rate(v):return round(v,5)
data=[]
for n in (640,7680):
    raw=json.loads(Path(f'trial-{n}-16-0.json').read_text())
    for r in (1,8,64,120):
        rows=[x for x in raw['samples'] if x['reuse']==r]
        assert len(rows)==24 and len(set(x['output'] for x in rows))==1
        for w in (4,8):
            a=[x for x in rows if x['width']==w]
            dt=med(a,'kernel')
            ops=2*4*2048*n*r
            size=raw[str(w)]['input']+raw[str(w)]['output']
            assert size==16*16384+n*2048*w//8+n*16
            data.append(dict(N=n,width=w,reuse=r,bytes=size,ops=ops,intensity=rate(ops/size),GBs=rate(size/dt),TOPS=rate(ops/dt/1000),unique_TOPS=rate(ops/dt/1000/r),kernel_us=dt/1000,mad_us=s.median(abs(x['kernel']-dt) for x in a)/1000,wall_us=med(a,'wall')/1000,pack_us=med(a,'pack')/1000,upload_us=med(a,'upload')/1000,read_us=med(a,'read')/1000))
        x,y=data[-2:]
        print(n,r,*[round(j[k],3) for j in [x,y] for k in ('kernel_us','wall_us','TOPS')],round(100*(1-x['kernel_us']/y['kernel_us']),2))
with open('summary.csv','w',newline='') as f:
    d=csv.DictWriter(f,fieldnames=data[0].keys());d.writeheader();d.writerows(data)
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 510" font-family="sans-serif" font-size="13"><rect width="100%" height="100%" fill="#111c2b"/><g fill="white"><text x="40" y="35" font-size="21">235   |   Phoenix • 16 tiles • kernel medians</text>']
for i,(key,title) in enumerate([('TOPS','Executed TOPS including repeats'),('GBs','Scheduled GB/s')]):
    x0=70+i*435
    Y=math.ceil(max(v[key] for v in data)*1.05*10)/10
    svg.append(f'<text x="{x0}" y="80">{title}</text>')
    for j in range(5):
        y=355-j*60
        svg.append(f'<path d="M{x0} {y}h340" stroke="#455366"/><text x="{x0-54}" y="{y+4}">{Y*j/4:.2f}</text>')
    for j in range(4):
        svg.append(f'<text x="{x0+j*110}" y="377">{10**j}</text>')
    for j,(n,w,color) in enumerate([(640,4,'#76ede0'),(640,8,'#ffcb71'),(7680,4,'#60beff'),(7680,8,'#ff879a')]):
        pts=[(x0+110*math.log10(d['intensity']),355-240*d[key]/Y) for d in data if (d['N'],d['width'])==(n,w)]
        path=' '.join(f'{x},{y}' for x,y in pts)
        svg.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for x,y in pts:svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        if not i:svg.append(f'<text x="{70+205*j}" y="450" fill="{color}">N = {n} • INT{w}</text>')
svg.append('<text x="235" y="410">Arithmetic intensity • operations per scheduled byte (log scale)</text><text x="70" y="486">Each series repeats identical work 1, 8, 64 and 120 times. Only the first product is unique.</text></g></svg>')
Path('intensity.svg').write_text(''.join(svg),encoding='utf8')
