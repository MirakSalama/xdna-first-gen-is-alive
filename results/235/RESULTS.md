# 235 · Streamed INT8 × INT4 vs INT8 × INT8

**No application promotion.** 16 tiles passed exact integer checks on four changed-input controls and 192 measured matrices. 20 blocked before submission. At N 7680 and reuse 1, INT4 reduced the kernel median 38.6% but more than doubled the measured wall time. Packing dominated, with substantial kernel variability. Reuse 8 already favored INT8.

|N|Reuse|Kernel INT8 → INT4 µs|Wall INT8 → INT4 µs|
|---:|---:|---:|---:|
|640|1|1560.15 → 1002.60|2890 → 4276|
|640|8|1616.55 → 1671.95|3401 → 4903|
|7680|1|2172.05 → 1333.75|14775 → 30148|
|7680|8|2229.65 → 2530.10|15457 → 30268|
|7680|120|6029.90 → 13607.65|19469 → 41722|

At N 7680 reuse 1, median absolute deviations were 94.65 and 596.85 µs respectively. Packing took 12.304 and 27.488 ms. Twelve interleaved calls per point, same signed weights [−8,7] at both widths. Activations [−7,7]. NumPy INT32 reference, control seed 135 and trial seed 235. Count two operations per MAC for 4×2048 by 2048×N. Each repeat accumulates the same product on tile, so divide by reuse for unique work. No extra tokens. Wall includes packing, upload, launch, read and unpack, excludes reference and setup.

Scheduled bytes include 16 headers of 16 KiB each (8 KiB activation plus repeat and padding), weights and INT32 output. GB/s uses scheduled bytes divided by kernel time. No DRAM counters. The local-reuse 228 rates have different timing boundaries.

![Effective TOPS and scheduled bandwidth across reuse levels](intensity.svg)

[All points](summary.csv) · [640 samples](trial-640-16-0.json) · [7680 samples](trial-7680-16-0.json). Adjacent env and idle files record program hashes, versions and release checks.

The 20-tile link exposed a physical shim 0 dependency. A revised relay hit the compiler restriction “objectfifo cannot be in more than one ObjectFifoLinkOp”. Stopped at two failures. The public runner limits compilation to the verified 16-tile path. No model-layer trial justified.

## Reproduce

Use [234 setup](../234/RESULTS.md) in a fresh directory and dedicated cache. With PowerShell 7, from this directory, each successful build, check and report exited 0. The two 20-tile failures are excluded. The relay revision affected only the five-column branch.

```powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
foreach($n in 7680,640){
  foreach($b in 4,8){pwsh -NoProfile -File ./compile.ps1 -N $n -Bits $b -Tiles 16}
}
. ./env.ps1
& $py -B bench.py 7680 16 0
& $py -B bench.py 640 16 0
& $py -B report.py
```

[Sources, credit and license notices](../SOURCES.md) · [Measured files and source](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/235)
