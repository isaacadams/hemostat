# Hemostat and RTK 1.4.0

> **Historical audit.** The findings below describe earlier revisions. For current command coverage, stdin and limits, see [native filters](docs/filters.md), [usage and hooks](docs/usage.md) and [declarative filters](filters/README.md).

Hemostat wraps an explicit noninteractive command and stores combined output for exact replay, line ranges and literal searches. RTK also provides command-specific parsers, shell integration, piped input workflows and usage accounting. Hemostat lacks automatic rewriting and savings tracking. Child stdin is disconnected. Logs require manual cleanup and can contain secrets.

## What the upstream tests exposed

The [runner tests](https://github.com/rtk-ai/rtk/blob/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/src/core/runner.rs), [argument handling](https://github.com/rtk-ai/rtk/blob/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/tests/exec_equivalence_test.rs), [stdin](https://github.com/rtk-ai/rtk/blob/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/tests/pipeline_stdin_test.rs) and [recall accounting](https://github.com/rtk-ai/rtk/blob/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/tests/recall_accounting_test.rs) informed independent checks of overlapping behavior.

- Replaying the [Bun failure fixture](https://github.com/rtk-ai/rtk/blob/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/tests/fixtures/bun_test_failures_raw.txt) exposed numbered source excerpts crowding out the first expected and received values. Eight warnings could also hide a later fatal error. Preview selection now favors failures and assertion values over both. ANSI color codes are removed from previews. Raw replay remains unchanged.
- [75 upstream fixtures](benchmarks/replay.txt) matched byte for byte after capture and replay. Columns give filename, original bytes and preview bytes. This used cat, so the exit status belongs to cat. The check measures storage fidelity only. To repeat, run [replay.py](benchmarks/replay.py) with a local RTK 1.4.0 checkout as its argument after building hemostat.
- [Workflow checks](tests/workflows.py) cover parallel IDs, quotes and empty arguments, signals, mixed line endings, repeated matches, UTF-8 clipping and the 16 MiB boundary. Above that limit only raw replay is available.
- The updated build kept 24/31 selected details across the same ten logs. The demo reply matched apart from the random ID. It still missed 7 of 15 failures on the multi-error log. A notice now flags the preview cap. Use show with --errors or inspect the full log. Keyword matching still has false positives and misses. The original token totals are historical.

## Allocation profile

A release Blood allocation profile of show --lines 1:1 on one million short lines dropped from 19.2 MiB to 1.9 MiB of tracked allocations. The previous line index alone took 15.3 MiB. The new scanner walks newline boundaries and batches filtered output. It still reads the whole eligible file. Tracked allocations differ from peak resident memory.

## Local performance measurements

Compared [a42b52f](https://github.com/isaacadams/hemostat/commit/a42b52fac6e292de6e4ebc75a0434a9b00cfca13) with the fixes in this audit on Linux x86-64 with Blood 0.0.22 release builds. These are before/after measurements of Hemostat alone. Each case used one warm-up per binary and 11 paired runs in randomized order pinned to one logical CPU. Times include process launch and file I/O with warm caches, with output discarded. Memory is median Linux wait4 peak RSS, subject to a roughly 10 MiB launcher floor. Small differences may be noise.

| Workload | Before ms | After ms | Before MiB | After MiB |
|---|---:|---:|---:|---:|
| 100k pass lines plus error | 79.81 | 17.08 | 10.38 | 10.38 |
| 1M short lines | 144.59 | 22.20 | 20.20 | 10.38 |
| 4 MB single line | 17.51 | 14.20 | 10.38 | 10.38 |
| 50k warnings plus error | 39.26 | 11.34 | 10.38 | 10.38 |
| 2M blank lines | 260.26 | 29.46 | 35.48 | 10.38 |
| 17 MB preview bypass | 12.91 | 13.30 | 10.38 | 10.38 |
| Run true | 7.92 | 9.07 | 10.38 | 10.38 |
| First line of 1M | 12.99 | 2.80 | 20.11 | 10.38 |
| Search 100k lines | 10.82 | 9.95 | 10.38 | 10.38 |
| 17 MB raw replay | 3.57 | 5.10 | 10.38 | 10.38 |
| Filter 50k warnings | 26.11 | 25.03 | 10.38 | 10.38 |

The three slower medians warranted a separate 51-pair check. Preview bypass measured 15.11 → 14.73 ms, run true 8.66 → 8.65 ms and raw replay 2.86 → 2.82 ms. No consistent speed change appeared for these paths.

[Raw measurements](benchmarks/profile-results.jsonl) store each elapsed time in ms and peak RSS in KiB. Build each revision separately with blood build --release. Run the [harness](benchmarks/profile_cli.py) with paths to both executables, selecting an allowed CPU on your machine.

    N=11 taskset -c 1 python3 benchmarks/profile_cli.py /path/to/old /path/to/new
