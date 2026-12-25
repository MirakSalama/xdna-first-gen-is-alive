# 241 · Offline dictation during RTX inference

**The NPU encoder reduced stop-to-text latency in all 12 busy pairs and all 12 idle pairs.** Under RTX load it took 50.85% less time and 75.90% less worker CPU time. It used about 518 MiB more steady working set and showed more variable GPU time to first token. The evidence supports quicker dictation on this machine. It does not establish faster GPU generation, improved battery life or accuracy on real microphones.

[237](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/36d0d74bf4ec109af3d7751bc40706344c52dbb7/results/237) measured 1.187 → 0.482 s and 5.305 → 1.344 CPU seconds under a different RTX load and two shorter clips. This run uses new clips and a streaming GPU server, so the percentages below use concurrent controls from 241.

|Worker|Stop to text, s|CPU s|RSS / peak MiB|WER|GPU TTFT ms|GPU tok/s|GPU util.|
|---|---:|---:|---:|---:|---:|---:|---:|
|CPU, idle|1.394 ± .559|6.180 ± 2.508|912 / 915|0.78%|—|—|0%|
|NPU, idle|0.614 ± .159|1.508 ± .664|1431 / 2308|0.39%|—|—|0%|
|CPU, RTX busy|1.467 ± .598|6.484 ± 2.680|912 / 915|0.78%|23.57 ± 3.13|277.59 ± 1.67|87.75%|
|NPU, RTX busy|0.721 ± .257|1.563 ± .641|1431 / 2308|0.39%|28.78 ± 13.22|280.91 ± 3.48|89%|
|RTX only|—|—|—|—|33.35 ± 7.93|283.58 ± 1.55|89%|

Median ± median absolute deviation across clips and rounds. Speech timings vary with length. RSS is the worker's median post-request Windows working set, peak includes initialization. Both workers stayed loaded. The RTX server was resident even when idle. Device-wide memory median was 1,056 MiB. Whole-system energy unavailable.

|Fictional voice|Seconds|Busy CPU → NPU s|Errors CPU → NPU per unique clip|
|---|---:|---:|---:|
|af_heart|8.809|0.645 → 0.247|0 → 0 / 29|
|bm_george|14.890|1.138 → 0.501|0 → 0 / 43|
|am_michael|24.160|1.793 → 0.725|1 → 0 / 79|
|bf_emma|30.723|2.280 → 0.991|1 → 1 / 107|

## Protocol and reliability

Four offline Kokoro voices reading original English fiction. Sixteen-bit mono 16 kHz PCM, byte hashes checked. Identical audio, ten-second chunk limit, frontend, Parakeet decoder and scoring. CPU control uses ONNX Runtime CPU encoder. NPU uses the 237 bundle with 24 encoder layers on XDNA. Host still runs frontend and decoding. Each worker warms on silence and a clip. Three rounds, alternating idle/busy and CPU/NPU order per clip, one GPU-only baseline per round. The client times dispatch of an already recorded clip through receipt of the result, including chunking, scoring, hashing and IPC. Worker seconds and CPU time isolate chunking and transcription. This simulates submitting the entire recording after stop. There was no microphone use.

Word Levenshtein distance against the independent scripts after lowercasing and extracting alphanumeric words. Replays produced identical digests within each backend, 3/4 transcripts matched across backends. Two versus one errors over 258 distinct words, repeated three times per condition. The NPU missed one word-level check too. This small synthetic corpus cannot establish a general WER advantage.

Local llama.cpp CUDA 13, RTX 4050 Laptop, all 25/25 layers offloaded, Qwen2.5 0.5B Instruct Q4_K_M. Greedy, 18 prompt tokens, no prompt cache, context 4096, 2048 generated tokens ignoring EOS. Warmup of 32. Every busy speech request spanned the first streamed content and ended before generation completed. TTFT starts at HTTP request, decode rate uses server timing. All 27 measured GPU replies had one byte digest. Utilization is the median of 100 ms nvidia-smi samples per request window including the generation tail. Polling and unrelated GPU clients can affect readings. This does not isolate the shorter speech interval.

An initial server preflight could not verify offload at low verbosity. The first full run then reported a nonzero worker exit after measurements. Both are excluded. Keeping the engine referenced until worker exit, as in 237, passed a short demo and all three blocks with both exits zero, placement checks, final idle and unchanged Performance mode. No driver changes.

## Demo and replay

Use a separate working copy with the matching Phoenix AI sources and local 237 assets. Put 241_speech alongside 237_dictation and stage its private-bundle following 237. Copy the included 241 chunker.py into apps/npu_dictate in **that isolated copy only**. Use the exact source line endings listed in the sources guide. The 237 pins and npu.json remain the reference. See run.py for relative CUDA 13, llama-server and phase-c2 model paths. Set VOICE to the existing Kokoro files. No downloads in these scripts. Use the offline Kokoro Python environment for voices.py and Phoenix AI Python 3.13.5 with ONNX Runtime 1.30.0 for the benchmark. Verify voice hashes before comparing. Choose demo for one clip, or trial for the full grid. The bench opens a temporary authenticated loopback endpoint and shuts it down at exit.

```powershell
& $voicePython -B voices.py
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='4'
$py='../../dist/Phoenix-AI-Portable-win-x64/App/runtime/python/python.exe'
& $py -B run.py demo
# Full measurement in a fresh directory
& $py -B run.py trial
python -B summary.py
```

Windows 11 · Ryzen 5 8645HS · XDNA Gen 1 · AC Performance · XRT 2.21.0 · driver 32.0.20102.4480 · firmware 1.5.5.391 · columns 1–4 of five. Research only. No runtime or profile changes.

[Raw records and scripts](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/241) · [Environment, sources and licenses](https://github.com/MirakSalama/xdna-first-gen-is-alive/blob/main/results/SOURCES.md)
