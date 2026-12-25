# 233 · Fused attention on Windows XDNA 1

**Pass for 1–16 workers.** On an 8645HS, four independent columns finished the 256 units in 3.881 ms. Putting four workers behind one memory tile took 4.840 ms for the same amount of work (+24.7% time). At fixed work per worker, four such funnels reached 358.36 GOP/s. The 16-worker call took **213.614 ms including Python packing, transfers and unpacking**. Kernel rate alone would greatly overstate application performance.

Windows port of [Tiberiu Rezus’s MIT design, section 13](https://github.com/tibrezus/xdna-npu-toolkit/blob/f85ad5e1ffc4bb49834c632bd3764d63823db140/iron/results/fused-attention-bound-measurements.md). Linux numbers are his published measurements. Different machines, builds, driver stacks and sessions preclude an OS speedup claim. No Linux rerun. The peer's 139 ms forward extrapolation and 361 GOP/s projection are estimates.

|Layout|Units|Linux µs / GOP/s|Windows µs, p5 / median / p95|Windows GOP/s|Wall ms|Lowered BD nodes|
|---|---:|---:|---:|---:|---:|---:|
|flat4|256|6694 / 80.20|3824 / 3881.3 / 4022|138.32|53.981|32|
|w4|256|8303 / 64.66|4798 / 4840.3 / 4928|110.92|50.384|57|
|w8|512|8851 / 121.32|5155 / 5225.5 / 5335|205.48|99.266|114|
|w12|768|9394 / 171.46|5554 / 5612.1 / 5698|286.99|155.045|171|
|w16|1024|9942 / 216.00|5919 / 5992.6 / 6095|358.36|213.614|228|

Sixty interleaved submit/wait samples per arm with synced resident buffers. Peer convention counts 2,097,152 MACs per unit once, excludes softmax. Three separate wall passes include packing from prepared arrays, upload, execution, read and decode. Reference scoring and compilation excluded. With just four units and one active column, 1 / 2 / 4 workers took 503.05 / 543.10 / 674.85 µs at the median. XRT reserved columns 1–4 even for the narrow arms.

## Correctness and routing

BF16 Q[128,128], K and V[64,128], 8×8 blocks. Each of 16 query tiles has eight rows. Unscaled row softmax of QKᵀ followed by multiplication by V. Each worker takes 16 / rows query tiles. Memory tile splits Q, distributes shared KV and reassembles C. Three shim tasks per active column. Q, KV and C each schedule 32 KiB per unit, or 96 MiB total at w16. Descriptor nodes include rings. No physical DDR counters.

Gaussian inputs scaled by 0.3 and rounded to BF16. [Host checks](host.json) covered numbered permutations and unique KV for 1,024 and 2,816 units, with FP32 reference within 5.40e-7 of independent FP64. Two changed input gates per arm (seed 1234 reset, then 4321 sequential in wide and reset in small). All units finite and cosine above 0.99 on gates and three wall readbacks, worst 0.99996549, max absolute error 0.011306 rounded up. Timed resident calls omit readback. Linux w16 reports 0.999969 gate and 0.999965 measurement. [Small](small.json) · [Wide](wide.json) · [Route audit](wide.routes.json) · [Versions and hashes](wide.env.json).

Compiler fixes included matching the IRON keyword, space-free cache and linking installed LUT definitions for the four missing exp symbols. The first small worker failed on teardown (3221225477), so its timing was discarded. Keeping handles alive through isolated worker exit passed, parent confirmed idle and unchanged Performance mode. **20 skipped**. This graph needs two independent input channels per column. Five columns require ten, exceeding eight on the four direct shims. A relay changes the comparison.

## Reproduce

Use a clean copy, PowerShell 7 and [234 prerequisites](../234/RESULTS.md). Set IRON_HOME and a dedicated space-free PHX_CACHE. Run from this directory, keeping compiler logs for the route validator. Final host, builds, audits and workers exited 0. Stop on the first error.

```powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
. ./env.ps1
& $py -B fixture.py > host.json
Enable-Compiler
foreach($r in 1,2,4){ & $py -B design.py $r 1 4 *> "lut$r.log" }
& $py -B attention.py audit small
& $py -B -X faulthandler attention.py small
foreach($j in '1 4 256','4 1 256','4 2 512','4 3 768','4 4 1024'){
  $r,$c,$u=$j.Split(' ')
  & $py -B design.py $r $c $u *> "r${r}c${c}u$u.log"
}
& $py -B attention.py audit wide
& $py -B -X faulthandler attention.py wide
```

[Sources, credit and license notices](../SOURCES.md) · [Measured files and source](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/233)
