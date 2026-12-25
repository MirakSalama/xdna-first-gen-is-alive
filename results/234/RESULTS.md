# 234 · Direct Windows XRT starter kit

**31 of 31 signed matrix products exact** in a clean folder. One Phoenix column (1) on Ryzen 5 8645HS, Windows 11. No model, fallback provider, ONNX graph, app or driver changes. This answers the placement question in [Janas #64](https://github.com/prabanta-dev/janas/issues/64) for a direct signed kernel. The peer's unsigned ONNX MatMulInteger test is a different path. Second-machine verification remains open.

## Run one product

Use a clean writable copy of this folder, with PowerShell 7 on AC, an idle Phoenix NPU already in Performance mode and five visible columns. Use an existing Windows IRON installation. Tested with Python 3.13.5, mlir-aie 1.4.3, llvm-aie 22.0.0.2026090701+3e93bf7b, NumPy 2.5.4, ml_dtypes 0.6.0, VS x64 C++ tools with vswhere and Launch-VsDevShell, XRT 2.21.0, driver 32.0.20102.4480, firmware 1.5.5.391. Other versions untested.

Set IRON_HOME to the parent of python313/python.exe, mlir-aie/ironenv/Lib/site-packages (mlir_aie and llvm-aie) and xrt_sdk/xrt/python/pyxrt.pyd. The AMD system directory must supply xrt-smi.exe. [env.ps1](env.ps1) sets DLL and Python paths for this shell. Adjust those path definitions if your layout differs. Use a fresh, space-free cache. No downloads.

```powershell
$env:IRON_HOME='D:\iron'
$env:PHX_CACHE='D:\aie-cache\product'
./run.ps1 -Build
# For subsequent checks with matching hashes
./run.ps1
```

**Expected** exit 0, full signed product and 31/31 exact, followed by the idle confirmation. The measured clean build and test exited 0. Abort on missing prerequisites, unsupported backend, busy device, changed program or incorrect output. Simulated absent-device and CPU requests both rejected. To inspect backend refusal with an existing build, dot-source env.ps1 and run `& $py -B check.py cpu` (expected nonzero). No physical device removal tested.

## What it proves

[product.cc](product.cc) takes 128 bytes of row-major signed INT8 A then B. Two native 4×8×8 blocks return 256 bytes of INT32. Identity first, then alternating changed and original inputs against independent Python integer dot products. [Full input, expected and returned matrices and all samples](observed/product.json) · [build hashes](observed/build.json) · [XRT environment](observed/product.env.json) · [idle](observed/product.idle.json).

Setup 58.045 ms excludes compilation, imports and ownership polling. First wall 508.5 µs, subsequent 30 median 196.8 µs including staging and readback. XRT process and partition observed before and after, isolated worker exit releases handles. No peak throughput claim. See Abhiram Jayasankar's direct-XRT work and the Phoenix 136/169 foundation in the credits.

[Sources, credit and license notices](../SOURCES.md) · [Measured files and source](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/234)
