# 238 · When prepacking pays for INT4

The **24-bank host stream passed**. Median time from activation packing to unpacked INT32 output fell 22.54% at N=7680, reuse 1. The mapped-buffer comparison lost 6.15%. There is no general INT4 win.

[235](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/36d0d74bf4ec109af3d7751bc40706344c52dbb7/results/235) measured 27.488 ms of packing, 1.334 ms submit/wait and 30.148 ms total for INT4 versus 14.775 ms total for INT8. New comparisons use fresh interleaved controls on the same 16-worker binaries. Lower is better.

|N=7680, reuse 1, median ms|INT8|INT4|INT4 change|
|---|---:|---:|---:|
|235 pack function in this run|14.949|28.602|+91.3%|
|NumPy preallocation|10.613|21.968|+107.0%|
|Rust fresh packing|5.545|4.755|−14.2%|
|Two cached packets, full upload|3.342|2.920|−12.6%|
|Two mapped XRT buffers, header sync|2.563|2.721|+6.2%|
|24 cached packets, full upload|3.650|2.827|−22.5%|

## Controls and costs

Four signed activation rows × 2048 by 2048 × N. Both widths represent exactly the same signed weights in [−8,7]. For each N of 640 and 7680, two warmup rounds then 12 rounds, fresh activations each round, alternating complete weight banks, shuffled implementations and alternating width order at each reuse of 1, 8, 64 and 120. Reuse repeats the product inside the kernel. Every returned element equals an independent NumPy INT32 contraction times reuse. 960 timed calls, 12 distinct output hashes per shape and reuse. See [all medians, median absolute deviations and paired intervals](summary.csv).

N=640 cached at reuse 1 moved only 1.727 to 1.723 ms. At N=7680 reuse 8, 64 and 120 the cached INT4 path took 0.5%, 63.3% and 94.5% longer. Two-bank cached reuse 1 had an inconclusive 95% paired saving interval of −0.043 to 1.357 ms. We tested the realistic larger working set separately.

The host breakdown in host7680.json attributes about 9.62 ms to layout and 18.90 ms to nibble handling in the decomposed path. The preallocated vectorized version still needed 7,864,320 bytes of scratch. Rust writes the lane order directly with BMI2, avoiding a full temporary transpose and separate nibble arrays. Its header also preserves the four activation/control blocks per column. Host parity against 235 precedes device testing.

In the two-bank run INT8 then INT4 job setup took 69.84 and 13.27 ms, order dependent. Mean one-time packet preparation was 5.079 and 4.754 ms, additional mapped-buffer initialization 3.046 and 1.458 ms. Peak mixed process working set was 429,748,224 bytes. Mapped buffers retain weights in host-visible XRT allocations. Four 65,536-byte header ranges are synchronized per call. The NPU still reads the scheduled weights. No tile-resident claim.

## Confirmation

24 distinct matrices and activation sets, four warmup pairs, three passes, balanced randomized width order. All 144 timed results exact. The gate in stream.py required at least 10% lower median wall time and positive lower paired bound. The 95% percentile bootstrap of median savings was 0.496–1.033 ms over 72 pairs, 10,000 resamples. Repeated banks limit independence. Each pass favored INT4. The joint process reached 795,369,472 bytes peak, including references and both packet sets.

|ms except bytes|INT8|INT4|
|---|---:|---:|
|One-time packet median|5.235|3.659|
|Scheduled input bytes incl. 262,144 header|15,990,784|8,126,464|
|Header update|0.044|0.039|
|Upload including sync|0.915|0.499|
|Submit/wait|2.312|1.996|
|Read and unpack 122,880 bytes|0.084|0.077|
|Total median ± MAD|3.650 ± 0.353|2.827 ± 0.497|

Stages have separate medians. Counts describe scheduled payloads, without bus counters. Validation follows the timer. This is a streaming workload, with model projections tested separately in [240](../240/RESULTS.md).

## Replay

Use a fresh sibling 238_prepack beside 235_streamed with its verified binaries and trial manifests. See the environment link below. Run in PowerShell 7 with an idle NPU, BMI2 and assertions enabled. Stop on any nonzero exit.

```powershell
. ../235_streamed/env.ps1
Enable-Compiler
rustc -C opt-level=3 -C target-cpu=native --crate-type cdylib pack.rs -o pack.dll
foreach ($n in 640,7680) { & $py -B run.py host $n }
foreach ($n in 640,7680) { & $py -B run.py trial $n }
python -B summary.py
& $py -B stream.py
python -B gate.py
```

Windows 11 · Ryzen 5 8645HS · XDNA Gen 1 · AC Performance · XRT 2.21.0 · driver 32.0.20102.4480 · firmware 1.5.5.391 · columns 1–4 of five. Research only. No runtime or profile changes.

[Raw records and scripts](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/238) · [Environment, sources and licenses](https://github.com/MirakSalama/xdna-first-gen-is-alive/blob/main/results/SOURCES.md)
