# 237 · Offline dictation alongside RTX inference

**Scoped pass for responsiveness and worker CPU demand.** Matched text hashes on every clip in all four arms. Zero errors on 53 words, three on 49. Combined normalized word error 3/102 = 2.94% on two distinct fictional clips. Repetitions do not enlarge this sample.

|Parakeet v2 path|RTX load|Median stop to text s|Median worker CPU s|Median RTX busy % / used MiB|
|---|---|---:|---:|---:|
|CPU INT8|idle|1.1731|5.2344|0 / 509|
|24-layer NPU encoder|idle|0.4664|1.2500|0 / 509|
|CPU INT8|busy|1.1866|5.3047|81 / 1324|
|24-layer NPU encoder|busy|0.4819|1.3438|87.5 / 1324|

With a concurrent GPU workload the encoder path reduced median wall time by 59.4% and worker CPU time by 74.7%. CPU time sums worker threads and excludes independent scoring. CPU frontend and decoder remain active. No equivalent verified Radeon path or whole-system energy control. No GPU speedup claim.

[CPU samples](cpu.json) · [NPU samples](npu.json) · [Asset pins](pins.json). CSV files use backend-0 for idle and backend-1 for busy, NVIDIA utilization percent and memory MiB sampled every 200 ms. Separate warm workers, CPUExecutionProvider alone or XRT PID on columns 1–4. AC Performance and idle confirmed. Playbacks use 16 kHz mono PCM16 cached fictional fixtures from 024, approximately 15.5 and 15.3 seconds. Same ten-second chunker, two pieces each. Order 0 1 1 0 0 1 per condition. Timing starts at dispatch of buffered audio and includes IPC, chunking, transcription and text validation. Excludes recording and model setup. Word edits use lowercased alphanumeric tokens.

The fixed CUDA workload used llama.cpp on the RTX 4050, Qwen2.5 0.5B Instruct Q4_K_M, greedy seed 237, 3800 tokens ignoring EOS. The initial missing CUDA DLL path prevented the busy arm. With the cached CUDA 13 directory on the child PATH both logs showed 25/25 layers offloaded, 3799 decode steps and clean exit. Worker checks required GPU process overlap. No microphone or network input.

## Reproduce

Use a clean Phoenix AI experiments/237_dictation folder. Requires the matching local Phoenix AI dictation pipeline and chunker, paired clip0/clip1-continuous.wav and .txt files under cache/024_voice, cached llama-completion, CUDA libraries and same GGUF. See test.py for relative layout, SHA-256 in the sample files. No runtime, audio, transcripts or weights redistributed. On other clips recompute error against independent transcripts and label the result separately. Public staging reads the pinned list directly. Original local staging used the matching Starter-Models manifest. Both final steps exited 0.

```powershell
./stage.ps1 -Source $existingParakeetFolder
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='4'
& '../../dist/Phoenix-AI-Portable-win-x64/App/runtime/python/python.exe' -B test.py run cpu npu
```

Python 3.13.5, ONNX Runtime 1.30.0, NumPy 2.5.4. Offline statistics can be checked without these assets. Credits to Abhiram Jayasankar, NVIDIA and the ONNX conversion authors below.

[Sources, credit and license notices](../SOURCES.md) · [Measured files and source](https://github.com/MirakSalama/xdna-first-gen-is-alive/tree/main/results/237)
