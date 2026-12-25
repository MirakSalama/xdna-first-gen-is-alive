# 240 · LFM3 layer 22 gate and up projections

**18.81% lower median wall time for this projection pair**. The full-model gate remains closed. A complete fused layer, time to first token and tokens per second were not measured here.

[238](../238/RESULTS.md) passed the streamed-weight gate. This trial uses two actual LFM3 1.7B 7680×2048 matrices from the existing BF16 checkpoint. Both arms use the same signed four-bit fitted values from the first 229 plan, stored as either sign-extended bytes or packed nibbles. Identical activation order, NPU placement, full packet uploads and INT32 readback. No weight precision change across arms.

|Both matrices|Expanded INT8 storage|Native INT4 storage|
|---|---:|---:|
|Weights, bytes|31,457,280|15,728,640|
|Scheduled input and output, bytes|32,227,328|16,498,688|
|Activation packing, ms|0.059|0.056|
|Upload, ms|1.782|0.951|
|Submit/wait, ms|4.175|3.759|
|Read and unpack, ms|0.145|0.135|
|Wall median ± MAD, ms|6.092 ± 0.674|4.946 ± 0.423|

Cold preparation, hashes and allocations in [layer.json](layer.json). Additional BF16 scales occupy 30,720 bytes and are outside the INT32 benchmark. The mixed process ended at 246,464,512 bytes working set, peak 343,105,536. Host packets stay allocated, both full matrices stream on every trial. Byte counts come from scheduled buffers. No direct DRAM or SRAM residency measurements.

## Checks and stopping point

Reconstructed normalized activations from three recorded 193 residual/operator pairs with BF16 rounding and power-of-two shift 5. Rotating four-row batches repeat one row. Refit the 166 symmetric per-output quantizer on the original checkpoint using three iterations. Four warmup pairs and 24 balanced shuffled pairs, all 96 timed arrays exactly equal to independent CPU INT32 contractions. Nineteen pairs faster. Paired bootstrap 95% interval for median savings 0.936–2.096 ms across repeated fixtures. Timing includes both launches through unpack, excluding reference checks. Stage medians need not sum.

The fused engine already uses a different packet format and combines scaling, nonlinear operations and state. This comparison excludes SiLU, down projection and downstream state. The historical 197 INT8 path would change quantization. The shortened 197.1 transfer omitted arithmetic. The earlier 229 mixed plan matched 0/6 complete sequences against 163 and the search found no exact winner in 36 attempts. None supplies evidence of token parity for replacing the fused implementation. Therefore no substitution, full-model trial or speed claim.

[Prior experiments 166, 193, 197, 197.1 and 229](https://github.com/MirakSalama/xdna-first-gen-is-alive/blob/36d0d74bf4ec109af3d7751bc40706344c52dbb7/README.md#197) · [Summary](summary.csv)

## Replay

Use a fresh 240_layer beside 235_streamed and the passing 238_prepack working copy. Set LFM3_SAFE to the local LFM3-1.7B model.safetensors, FIXTURE to the 193 fixtures.npz and PLAN to 229 precision.json. Match SHA-256 for fixture, plan and all four tensors in layer.json before comparing. Model data and recorded activations stay local.

```powershell
. ../235_streamed/env.ps1
Copy-Item ../238_prepack/pack.dll .
& $py -B layer.py
python -B summary.py
```

Windows 11 · Ryzen 5 8645HS · XDNA Gen 1 · AC Performance · XRT 2.21.0 · driver 32.0.20102.4480 · firmware 1.5.5.391 · columns 1–4 of five. Research only. No runtime or profile changes.

[Raw records and scripts](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/240) · [Environment, sources and licenses](https://github.com/MirakSalama/xdna-first-gen-is-alive/blob/main/results/SOURCES.md)
