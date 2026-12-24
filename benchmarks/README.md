# How much of the test log reaches an agent?

[AI task results, including follow-ups, elapsed time and cost assumptions](ai/)

The video compares [AI task results](ai/). The historical comparison below uses the [a42b52f build](https://github.com/isaacadams/hemostat/tree/a42b52fac6e292de6e4ebc75a0434a9b00cfca13). See the [follow-up audit](../AUDIT.md) for feature gaps, fixes and new performance measurements.

Hemostat returned **704 tokens** across ten logs and kept **24 of 31** selected details in the first response. [RTK 1.4.0](https://github.com/rtk-ai/rtk/releases/tag/v1.4.0) in error mode returned 12,454 tokens and kept 26. RTK test mode gave the shortest replies. The right choice depends on which details the agent needs.

| Command | Total tokens | Details retained | Median wall time |
|---|---:|---:|---:|
| Unfiltered | 91,068 | 31/31 | 3.29 ms |
| Hemostat | 704 | 24/31 | 11.21 ms |
| rtk err | 12,454 | 26/31 | 14.52 ms |
| rtk test | 498 | 6/31 | 12.53 ms |
| rtk summary | 779 | 8/31 | 9.78 ms |

## Read the tradeoff

Each cell below reports tokens / literal matches. The warning case accounts for 12,000 of the 12,454 RTK err tokens. Without it, RTK err returns 454 tokens versus 668 for Hemostat. The multi-error case supplies 15 of the 31 markers. Hemostat kept eight of those errors and missed seven because its early preview is capped. RTK err kept all 15. When a preview looks incomplete, retrieve more lines before trusting it.

| Case | Available | Unfiltered | Hemostat | rtk err | rtk test | rtk summary |
|---|---:|---:|---:|---:|---:|---:|
| pass100 | 1 | 903 / 1 | 48 / 1 | 10 / 0 | 52 / 1 | 139 / 0 |
| fail100 | 3 | 1829 / 3 | 83 / 3 | 42 / 2 | 74 / 0 | 58 / 1 |
| pass2500 | 1 | 22504 / 1 | 57 / 1 | 10 / 0 | 53 / 1 | 142 / 0 |
| fail2500 | 3 | 45030 / 3 | 89 / 3 | 43 / 2 | 72 / 0 | 61 / 1 |
| warnings | 2 | 12003 / 2 | 36 / 2 | 12000 / 1 | 39 / 2 | 112 / 1 |
| quiet | 0 | 0 / 0 | 22 / 0 | 10 / 0 | 0 / 0 | 1 / 0 |
| plain | 1 | 4540 / 1 | 42 / 1 | 75 / 1 | 45 / 0 | 82 / 0 |
| multi | 15 | 2385 / 15 | 114 / 8 | 150 / 15 | 40 / 0 | 94 / 5 |
| gcc | 2 | 74 / 2 | 95 / 2 | 42 / 2 | 74 / 2 | 45 / 0 |
| unittest | 3 | 1800 / 3 | 118 / 3 | 72 / 3 | 49 / 0 | 45 / 0 |

## Method

Eight synthetic cases plus captured GCC and Python unittest failures. The opening example shows the fail2500 case. Each wrapper received the same command replaying each fixture on stdout with its original status. All ten cases preserved exit status in the first measured trial. This tests generic wrapper modes. Native framework integrations may behave differently.

The tokenizer is js-tiktoken 1.0.21 with o200k_base. Totals use the first measured trial per case, stdout followed by stderr, including replay IDs. Token counts may vary with IDs and file paths. The markers are hand-selected substrings. Equivalent wording can fail this check. The fixtures were available during development and informed the handling of stack locations and resource failures. These are regression measurements, not a blind evaluation. Subsequent retrieval, agent accuracy, API billing and stream interleaving are outside this test.

Linux x86-64 on a cloud Xeon Platinum 8573C, one pinned logical CPU. Blood 0.0.22 release build with Clang 19. Two warmups and 25 randomized rounds per case. Median across 250 timed invocations per tool including process startup, replay and capture. The raw command has no filtering overhead.

## Reproduce

Run `python3 stats.py` in this directory for the saved results. It prints tool, median milliseconds, hits, available markers, preserved exit codes and tokens. See [trial data](logs.jsonl) and [token counts](tokens.jsonl). For a new run, start at the project root on Linux with GCC 14, Python 3.12 and Node 24. Adjust the logical CPU number as needed. The harness creates fixtures in the current directory, so use the scratch directory below.

```sh
blood build --release -o hemostat
scratch=$(mktemp -d)
cp hemostat benchmarks/*.py benchmarks/*.cjs benchmarks/*.json "$scratch/"
cd "$scratch"
curl -fLsS https://github.com/rtk-ai/rtk/releases/download/v1.4.0/rtk-x86_64-unknown-linux-musl.tar.gz -o rtk.tgz
echo 'de84bd34266d0bcf78b7a33c94e603611ad29df3eacf8cc24cec411466d141c9  rtk.tgz' | sha256sum -c -
tar -xzf rtk.tgz
npm ci
taskset -c 2 python3 logs.py
node tokens.cjs >tokens.jsonl
python3 stats.py
```

## Opening example

The opening uses the first measured reply from the synthetic fail2500 case. The three literal checks are `checkout.test.ts`, `expected 200 got 503` and `checkout.ts:37`. RTK (Rust) in err mode returned 43 tokens and retained the latter two. Hemostat (Blood) returned 89 and retained all three. See the full ten-log results above for cases where RTK kept more details.

Run from the repository root after building Hemostat. The following extracts the original 5,004 lines and replays the failing exit code. A fresh log ID can change the token count.

```sh
scratch=$(mktemp -d)
cp hemostat "$scratch/"
python3 - "$scratch/input.txt" <<'PY'
import json, sys
from pathlib import Path
with open("benchmarks/logs.jsonl") as f:
    row = next(r for r in map(json.loads, f) if r["case"] == "fail2500" and r["tool"] == "raw" and r["trial"] == 0)
Path(sys.argv[1]).write_text(row["output"])
PY
cd "$scratch"
printf '%s\n' '#!/bin/sh' 'cat input.txt' 'exit "$1"' > replay
chmod +x replay
./hemostat run -- ./replay 1
```

Use the printed ID with `./hemostat show ID --lines 2500:2504`.
