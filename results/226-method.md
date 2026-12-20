# Experiment 226 — Bonsai family consolidation

## Decision

Retain the isolated 4B, 9B and 27B paths for integration review. Each saved over 15% on the three requests combined and on the longer completion against archived 225. Keep 2B on 225. No installed client, routing, model or calibration file changed. See RESULTS.md for the timings, memory, per-task scores checked and run IDs. summary.json includes the measurements and source and binary fingerprints.

## Why this change

The 4B profile showed large costs across several recurrent steps. The original feed-forward substage of the measured layer took about 6 ms total. Hitting 15% on the prime task through just 24 such blocks would require saving over 4 ms per block (15% of the archived request time divided by 21 positions and 24 blocks). The recurrent part offered more room. Host submit and wait times include execution and transfers, so their totals cannot identify pure driver latency.

- build.py and delta.inc implement a 16-tile recurrent command for widths 2560, 4096 and 5120. Eight direct streams each feed two tiles in columns 1–4. Each tile handles one query/key group and two or three value heads. Convolution, normalization, both parameter projections, state update and gated readout stay in the same command. Constant weights are packed at setup. The updated state buffer supplies the next step.
- tuned.py retains 225's packed ternary matrices, omits unused attention heads where possible, and uses parallel vector operations for the early Hadamard stages while keeping the order of arithmetic. Final prime decode submissions fell from 886 to 710, 1032 to 808 and 1974 to 1590 respectively. The full comparison measures the combined change. It does not isolate each contribution.
- The 16-tile allocation matches 225, including its smaller auxiliary programs. There is no comparison with a different tile count here. Windows handles loading, orchestration, tokenization, buffer layout and validation. Model arithmetic runs on the NPU.

## Scope of validation

Each full worker loads verified local PTQ1 weights, checks the saved one-step signature, then runs the France capital prompt, a continued correction to Italy and a fresh prime completion. The correction consumes the outstanding last ID from the first request. These are capped raw completions of up to 3, 4 and 16 IDs. Stop IDs count. The benchmark checks IDs, complete vocabulary score hashes for generated outputs, and final attention, convolution and recurrent state hashes. Exact agreement establishes regression parity for these inputs only.

Setup starts after integrity checks, tokenizer construction and metadata inspection. Request times exclude setup and final state checks, include score hashing and use resident weights. Decode rate excludes the first ID. Peak MiB is the process high-water mark. Cold desktop launch and warm restart were outside scope. Some host compilation overlapped initial 4B and 9B testing. The reversed-order short comparisons and archived prime comparisons check sensitivity. The 27B full comparison ran once per engine. No sustained chat throughput claim.

## 2B diagnostic

225 already runs a complete recurrent block in one command. screen.py alternates the real first block against a deliberately invalid version with dummy activation preparation and rotations, preserving the transfer schedule. It uses 24 paired timings after warmup. The median paired saving was 2.023 ms. No diagnostic output may be used for generation. On the 225 counting workload (18.463 seconds, 101 positions), 15% would require about 1.52 ms net per recurrent block across 18 blocks. A shared implementation would have to retain about three quarters of the observed timing difference after computing the correct values and distributing them. This remains unproven. No valid 2B speedup was measured.
