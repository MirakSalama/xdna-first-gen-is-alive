# One signed matrix on Windows XDNA 1

Use this in a fresh directory with the [tested environment and layout](RESULTS.md). Point IRON_HOME to your existing IRON toolchain and PHX_CACHE to a dedicated writable path without spaces. Plug in and select Performance mode before starting. No downloads or system configuration changes.

```powershell
$env:IRON_HOME='D:\iron'
$env:PHX_CACHE='D:\aie-cache\product'
./run.ps1 -Build
```

The script builds one kernel, runs 31 signed products and prints an 8×8 output. Check for **31/31 exact**, the matching XRT partition in product.json and an idle confirmation. There is no CPU fallback. If a prerequisite is absent, review [env.ps1](env.ps1) against your installation. The kit was tested on one 8645HS.

[Observed matrices](observed/product.json) · [Measurements and limitations](RESULTS.md) · [Credit and licenses](../SOURCES.md)
