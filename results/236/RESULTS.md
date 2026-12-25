# 236 · Blind GGUF admission

**Blocked before inference. Zero eligible files in scope.** Froze the RC12 binary and 117-entry manifest plus [protocol](protocol.json) before selection. [Freeze](freeze.json) · [deduplicated decisions](inventory.json). Local inventory command `./inventory.ps1` exited 0. Size window 1,024–1,500,000,000 bytes, .gguf extension, workspace and local model caches. Among 19 distinct hashes, six were known scheduler controls, one the previous Qwen2 holdout, seven outside the required graph and five rejected by catalog. A catalog rejection alone does not diagnose its cause.

No new Llama or Qwen2 dense checkpoint up to 700M met the unseen requirement. No downloads. Reusing the scheduler holdout would invalidate the test. No reference, NPU timing, quality, memory, cancellation or compatibility result. The plan records same-file greedy CPU comparisons, raw and delivered answers, independent expected responses and lifecycle tests for a future eligible file.

Run `python ../verify-hardware.py` to check the archived control counts offline. A new inventory requires a private matching RC12 QA tree, scheduler freeze, prior holdout, ripgrep and explicit local roots, e.g. `./inventory.ps1 -Core $core -Roots $roots`. The public copy requires these arguments and omits workstation paths. Use a fresh output directory. No development executable distributed.

[Sources, credit and license notices](../SOURCES.md) · [Measured files and source](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/236)
