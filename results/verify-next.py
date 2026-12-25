"""Offline evidence checks for 238-241. Run with unoptimized Python 3.10+."""
from pathlib import Path
import json, hashlib, subprocess, sys, tempfile, shutil

assert __debug__
root = Path(__file__).resolve().parent

def data(p):
    return json.loads(p.read_bytes())

def verify(p, h):
    assert hashlib.sha256(p.read_bytes()).hexdigest() == h, p

for n in range(238, 242):
    here = root / str(n)
    for manifest in here.glob('*.env.json'):
        env = data(manifest)
        assert env['mode'] == 'Performance' and env['columns'] == 5
        assert data(here / manifest.name.replace('.env.', '.idle.'))['idle']
        for file, h in env['files'].items():
            parts = file.replace(chr(92), '/').split('/')
            if file.endswith(('.rs', '.cc', '.py')):
                verify((here if len(parts) == 1 else root / parts[-2][:3]) / parts[-1], h)
    names = {238:['n640','n7680','stream'],239:['trial','overlap'],240:['layer'],241:[]}
    for name in names[n]:
        d = data(here / (name+'.json'))
        assert d['owner'] == d['end'] and d['owner']['columns'] == [1,2,3,4]
        assert d['owner']['mode'] == 'Performance'
    if n == 239:
        trial = data(here / 'trial.json')
        assert len(trial['samples']) == 240
        for i, gate in enumerate(trial['gates']):
            assert gate['raw'] in (root/'233/wide.json').read_text()
            assert gate['max_abs'] <= 0.011306 and gate['min_cos'] > 0.99
        assert all(x['bank'] == x['i'] % 2 for x in trial['samples'])
    if n == 241:
        for tag, count in [('demo',5), ('trial',51)]:
            d = data(here/(tag+'.json'))
            assert d['idle'] and len(d['samples']) == count
            assert all(d['workers'][k]['exit'] == 0 for k in ('npu','cpu'))
            assert len({x['gpu']['answer'] for x in d['samples'] if x['busy']}) == 1
            verify(root/'237/pins.json',d['pins'])
            for file in ('voices.json','run.py','chunker.py','test.py'):
                verify((root/'237' if file == 'test.py' else here)/file,d['files'][file])
        for i in range(4):
            for kind in ['cpu','npu']:
                group = [x for x in d['samples'] if x['kind']==kind and x['clip']==i]
                assert len(group)==6 and len({x['digest'] for x in group})==1
    with tempfile.TemporaryDirectory() as tmp:
        for f in here.glob('*.json'):
            if f.name != 'decision.json':
                shutil.copyfile(f, Path(tmp)/f.name)
        if n == 241:
            shutil.copyfile(here/'trial.csv', Path(tmp)/'trial.csv')
        for name in (['summary.py','gate.py'] if n == 238 else ['summary.py']):
            subprocess.run([sys.executable,'-B',str(here/name)],cwd=tmp,check=True,stdout=subprocess.DEVNULL)
        assert (Path(tmp)/'summary.csv').read_text() == (here/'summary.csv').read_text()
        if n == 238:
            decision = data(Path(tmp)/'decision.json')
            assert decision == data(here/'decision.json') and decision['pass_gate']
    print(n, 'source pins, checks and summary OK')
