"""Check the archived numbers with Python 3.10+ using only the standard library."""
import csv
import hashlib
import json
import statistics as stats
from collections import Counter
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
root = Path(__file__).resolve().parent

def load(file):
    return json.loads((root / file).read_text(encoding="utf-8-sig"))

def digest(file):
    return hashlib.sha256((root / file).read_bytes()).hexdigest()

def check_env(prefix):
    env = load(prefix + ".env.json")
    assert load(prefix + ".idle.json") == {"idle": True, "mode": "Performance"}
    assert env["mode"] == "Performance" and env["xrt"] == "2.21.0"
    for path, sha in env["files"].items():
        if path.endswith((".py", ".cc")):
            assert digest(Path(prefix).parent / path) == sha, path

for label, sizes in (("small", [4]*3), ("wide", [256,256,512,768,1024])):
    prefix = "233/" + label
    check_env(prefix)
    routes = load(prefix + ".routes.json")
    results = load(prefix + ".json")
    for (name, r), units in zip(results.items(), sizes, strict=True):
        assert len(r["samples_ns"]) == 60 and len(r["end_to_end_ns"]) == 3
        assert r["owner"] == r["owner_end"] and len(r["owner"]["columns"]) == 4
        assert len({x["sha"] for x in r["gates"]}) == 2
        assert all(x["worst_cos"] > .99 and x["max_abs"] <= .011306 for x in r["gates"])
        assert routes[name]["scheduled_bytes"] == units*98304
        assert sum(int(x[2])*2 for x in routes[name]["shim"]) == units*98304
        t = stats.median(r["samples_ns"])
        assert abs(t/1000-r["p5_med_p95_us"][1]) < 1e-6
        assert abs(units*2097152/t-r["peer_Gops"]) < 1e-6
        assert stats.median(r["end_to_end_ns"])/1e6 == r["wall_med_ms"]
        print(233, name, t/1000, "us", routes[name]["bd_count"], "BDs")

prod = load("234/observed/product.json")
assert len(prod["runs"]) == 31 and prod["owner"] == prod["owner_end"]
assert load("234/observed/product.idle.json")["idle"]
for path, sha in load("234/observed/product.env.json")["files"].items():
    if path.endswith((".py",".cc")):
        assert digest("234/" + path) == sha
for r in prod["cases"]:
    expected = [[sum(a*b for a,b in zip(row,col)) for col in zip(*r["B"])] for row in r["A"]]
    assert expected == r["npu"] == r["cpu"]
print(234, "first / warm us", prod["runs"][0]["wall_ns"]/1000,
      stats.median(r["wall_ns"] for r in prod["runs"][1:])/1000)

with (root/"235/summary.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 16
for n in (640,7680):
    prefix = f"235/trial-{n}-16-0"
    check_env(prefix)
    raw = load(prefix+".json")["samples"]
    assert len(raw) == 96
    for reuse in (1,8,64,120):
        group = [x for x in raw if x["reuse"] == reuse]
        assert len({x["output"] for x in group}) == 1
        for w in (4,8):
            part = [x for x in group if x["width"] == w]
            assert len(part) == 12
            row = next(x for x in rows if [int(x[k]) for k in ("N","width","reuse")] == [n,w,reuse])
            for k in ("kernel","wall","pack","upload","read"):
                assert stats.median(x[k] for x in part)/1000 == float(row[k+"_us"])
            assert int(row["bytes"]) == 16*16384 + n*2048*w//8 + n*16
print(235, "192 paired outputs and 16 medians checked")

assert digest("236/protocol.json") == load("236/freeze.json")["protocol"].lower()
inventory = load("236/inventory.json")
assert len({r["sha"] for r in inventory}) == 19
counts = Counter(r["decision"] for r in inventory)
assert counts == {"scheduler control":6, "prior holdout":1, "outside graph":7, "catalog rejected":5}
print(236, counts)
texts = {}
for backend in ("cpu","npu"):
    d = load(f"237/{backend}.json")
    assert d["idle"] and d["gpu_exit"] == 0 and digest("237/test.py") == d["sha"]["test.py"]
    assert d["owner"] == ["CPUExecutionProvider"] if backend == "cpu" else d["owner"]["columns"] == ["1, 2, 3, 4"]
    for busy in (False,True):
        a = [x for x in d["runs"] if x["rtx"] == busy]
        assert [x["clip"] for x in a] == [0,1,1,0,0,1]
        for x in a:
            assert texts.setdefault(x["clip"],x["text_hash"]) == x["text_hash"]
        assert sum(x["errors"] for x in a) == 9 and sum(x["words"] for x in a) == 306
        with (root/f"237/{backend}-{int(busy)}.csv").open() as f:
            gpu = stats.median(int(x[0]) for x in csv.reader(f))
        assert bool(gpu) == busy
        print(237, backend, busy, "wall and CPU seconds", *(round(stats.median(x[k] for x in a),4) for k in ("external_s","cpu_s")), "GPU %",gpu)
print("Offline evidence checks passed. No hardware invoked.")
