# 243 · First text at the Phoenix AI client

**The staged Qwen worker got the first text to Phoenix AI 22.4% sooner, and finished the request 6.1% sooner than RC12.** The comparison uses the real PhoenixAI.dll LocalEngine callback in a headless harness. Display rendering and installed-app behavior remain unverified. This is a development build. No release, installation, profile migration or change to defaults.

## Matched client results

Windows XDNA 1, Performance. Qwen2.5 0.5B Instruct Q4_K_M, 24 layers and two feed-forward partitions, 16 tiles on columns 1–4, 1,024 context. Each worker starts with a verified private profile, then a 45-token request without prefix reuse and a 72-token continuation reusing 52. Greedy, 16 and 10 token caps. The first reply has seven text events in the candidate and eight output IDs including EOS. The follow-up has one text event. Startup is separate.

|Arm|Ready s|First generated s|First client text s|Full reply s|Decode tok/s|Follow-up text / full s|
|---|---:|---:|---:|---:|---:|---:|
|rc · frozen RC12|5.265|5.036|6.206|6.207|7.62|2.747 / 2.748|
|pair · 242 buffered|5.103|4.736|5.845|5.846|8.13|2.609 / 2.609|
|live · 242 + incremental text|4.937|4.728|4.815|5.827|8.15|2.319 / 2.605|

Four rounds in orders rc/pair/live, live/pair/rc, pair/rc/live, live/rc/pair after separate admission and task checks. Fresh process for each arm. Median time in seconds. Core TTFT starts inside generation. Callback timing starts before request serialization and stops when the managed client receives text or the final reply. Decode excludes first-token work. These short completions are poor estimates of sustained decode. Profile admission can dominate a first-ever launch, taking 36.35 s to ready for live versus 38.31 s for RC12 on separate fresh desktop pipe runs.

**Isolating streaming** with identical 242 scheduling, first text improved 17.6% on the short turn and 11.1% on the follow-up. Both improved in all four pairs. Short wall changed only 0.3%. Worst short wall rose from 5.848 to 5.854 s against pair, while RC12 reached 6.251. Short first-text MAD went from 0.002 to 0.015 s vs pair. All three peaked around 2,224 MiB worker working set. Four samples cannot establish population tails. The new feature handles latency to first text. Most of the full-request improvement came from 242.

Short live requests scheduled 21,436 submissions, 537,786,368 upload bytes and 152,199,168 read bytes. These are requested ranges. The live provider took about 5.59 s, including dense template processing and dispatch/wait. Outer preparation including Performance verification took about 77 ms and final checks about 154 ms. The earlier 242 profile isolated 93% XRT wait on two different prompts. This run does not split compute from driver wait. The next performance target is the uncached prompt. Test fewer dense prefill submissions with complete trace parity. Avoid adding a second packing path without evidence.

## Other paths and limits

- A longer cold-prefix dispatch note (148 input tokens) took 19.817 → 18.387 s on the desktop pipe. First text took 19.817 → 16.970 s. One pair, no long-window claim. Both returned the correct city in a sentence instead of the requested city alone, hitting the limit.
- Bionic-compatible authenticated loopback bridge. The streamed chat request after warmup took 3.378 → 2.358 s to first text vs pair and 3.378 → 3.370 s total. One pair only. Chat, native completion and text completion passed on the staged server. Bionic itself did not select this binary during testing.
- Optimizer model-chat protocol. Pair → live took 10.174 → 10.165 s including launch on the first request, then 2.645 → 2.593 s in the resident session. One pair. The protocol still returns one complete object. No streaming or Optimizer window claim.
- LFM3 1.7B native INT8, pinned 163 cache plus native embeddings, 177/187 programs, 992 usable tokens, 20 tiles on columns 0–4. One LocalEngine control, 1.747 → 1.708 s full and 17.63 → 17.80 tok/s. Peak 2,328 MiB on the first request. The follow-up reused the process but zero prefix tokens and peak rose 1 MiB. Both exceeded the requested list length. No measured LFM3 optimization. An equivalent CPU/RTX execution of this specific INT8 packet layout was unavailable. No QAD alias or alternate checkpoint was substituted.
- Of 31,457,280 pinned INT8 gate/up values at LFM3 layer 22, 26,402,901 lie outside signed INT4 range at unchanged scales. The read-only check walks the eight lanes after the 12 header/scale packets. Experiment 240 refitted weights. Direct replacement fails the representation gate. No changed fused layer, SiLU, down projection, residual, state or model speedup claimed.

## Correctness and usefulness

The candidate passed a frozen 24-layer trace including attention, KV, residual and first-step logits. Qwen and LFM3 matched RC12 output IDs, EOS, assistance flags, raw text and delivered answers across the practical fixtures. The host committed dense text as generated, withholding incomplete UTF-8, special tokens and beginnings consisting only of whitespace. Paths with possible rewrites or retries and LFM3 reasoning cleanup remained buffered. Desktop, managed client and HTTP cancellation after first text passed with recovery. Desktop prefix reuse reset to zero after cancellation. A guarded literal returned once. This safeguard is excluded from scoring. No retry occurred on the measured client turns.

Eight new checks outside calibration. Case-insensitive exact text after stripping outer whitespace. Keys are held in the scoring script and never sent as targets. Fixed histories include the same prior assistant turn in all arms. Qwen scored **5/8 raw and 5/8 delivered** across all three NPU builds. Both independent llama.cpp runs matched all eight token sequences, including the mistakes, using identical Q4_K_M and rendered token IDs. Both retokenizations matched. Qwen chose the wrong locker after its mapping changed, returned Florence for Italy and broke the city-only instruction. This points to checkpoint or prompt limits for these cases. It does not exonerate every operator. The eight checks are now known regression inputs.

LFM3 scored **5/8 raw and 7/8 delivered**. Two duplicate answers separated by a reasoning marker became valid after existing cleanup. No intelligence gain. The prior 372 historical matching IDs were a regression check. The supplied audit separately reported 10/28 raw answers correct. Neither is a score on these eight tasks.

On the warm short fixture, separate llama.cpp loopback controls took 0.136 s CPU (0/25 GPU layers) and 0.058 s RTX 4050 (25/25 offloaded) versus 3.398 s on the staged desktop pipe. Single observations with different transport and arithmetic, unsuitable as a matched device speed ratio. The NPU remains much slower here. No reference processor handled an NPU inference request.

## Evidence

[Client measurements](client.csv) · [Medians, MAD and maxima](comparison.csv) · [Protocol traces](protocol.csv) · [SSE arrivals](http.csv) · [Quality and token IDs](quality.csv) · [Fixtures](cases.json) · [SHA-256 and input IDs](proof.json) · [Weight gate](weight-gate.json) · [Integration matrix](integration.csv)

Rows use q for Qwen and l for LFM3. Time fields are seconds, peak is process MiB and arrivals are seconds from send. A reused process is distinct from a prefix hit. The quality file uses the model output as the reference delivery for CPU and RTX. No display timestamps are inferred.

The selected Bionic 4.0 worker and the shared local worker matched the older 1fab18f6 build. All 110 matching provider assets passed comparison with the RC12 manifest. RC12 packaged worker copies were 3422ad27. The staged incremental worker was 750b9319. Full hashes are in the proof. Production was left alone. The next delivery gate is an isolated foreground test measuring first paint, Stop and session reuse under each actual app. Keep opt-in status until then.

[Verify the exports offline](../verify-delivery.py) · [Upstream credits and licenses](../SOURCES.md). Source names in the matrix refer to the private research workspace. The offline verifier checks archived measurements and scoring. Hardware replay requires the local development builds and is not part of this publication.
