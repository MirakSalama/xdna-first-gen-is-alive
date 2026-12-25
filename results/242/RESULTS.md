# 242 · Scheduling real Qwen projections

**Qwen2.5 0.5B Instruct Q4_K_M finished 6.54% sooner on short fresh requests.** This was a Rust worker measurement. The follow-up [243](../243/RESULTS.md) tests the client path. No installed runtime changed.

|Worker request|Original seconds|Direct mapping|Paired submissions|Paired wins|
|---|---:|---:|---:|---:|
|Qwen fresh|4.446|4.439|4.155|6/6|
|Qwen cached repeat|0.587|0.594|0.549|6/6|
|SmolLM2 360M fresh|3.936|3.931|3.930|3/6|
|SmolLM2 cached repeat|0.479|0.479|0.480|3/6|

Windows Phoenix NPU, Performance, columns 1–4, 16 workers. XRT 2.21.0, driver 32.0.20102.4480. Both GGUFs use Q4_K_M at 1,024 context. The 24-layer Qwen graph has two feed-forward partitions. SmolLM2 has 32 layers and one partition. It stays serial. Mapped-only handoff lost 1.31% on cached Qwen. The combined Qwen arm reduced first generated time from 3.953 to 3.729 s and moved decode from 7.70 to 8.22 tokens/s. Each output was only four or five tokens.

Two separate profiled requests spent about 93% in XRT wait and 1.41% assembling headers and reordering results. Wait includes device work. [239](../239/RESULTS.md) improved a different attention workload. Core already uses native host code. The candidate instead submits independent gate/up and vocabulary projections in pairs, joins in order and preserves serial activation and residual dependencies. A pending plan keeps exclusive ownership until drained. Counts of submitted commands and requested transfers matched. This does not measure physical bandwidth.

Three warmups then six orders in one process per model. Each arm reset the prefix and immediately repeated the same request. Count and capital questions alternated. Worker wall covers prompt processing through decoded output, excluding process startup and client delivery. Peak process working sets shared across arms were 2,224 MiB and 1,471 MiB respectively. All 72 replies matched frozen RC12 IDs, text, stop conditions and top score hashes. Separate full first-step traces matched layer attention, KV, residual and final logits. This checks implementation parity only.

[Qwen rows](instruct.csv) · [Smol rows](smol.csv) · [Offline verifier](../verify-delivery.py) · [Credits and terms](../SOURCES.md). In each CSV wall and first are seconds, tps excludes the first token, peak is MiB, upload and read are requested bytes. The three-arm harness SHA-256 was 3663c9c50dad82c82d729e52b786f403ef39a3d9fe104de344b618836a0db204. The integrated two-part build was tested separately in 243. No experimental binaries or model weights are distributed.
