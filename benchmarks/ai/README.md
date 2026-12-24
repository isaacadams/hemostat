# Hemostat and RTK on AI tasks

A local language model attempted six one-edit repairs. The harness ran real GCC, Python unittest, Python and Node checks on small generated programs with deliberate faults. It applied a candidate replacement in a private copy and reran the check. A pass means the verification command exited successfully. The C tasks test syntax only. This measures constrained diagnosis and editing, not autonomous repository maintenance.

We used [Hemostat's Blood command filters](https://github.com/isaacadams/hemostat/tree/a196456d25aaf46333a179e8aa58162ce3de9084), [RTK 1.4.0](https://github.com/rtk-ai/rtk/releases/tag/v1.4.0) and unfiltered commands. GCC used RTK's gcc adapter and Hemostat run. Both wrappers used test mode for unittest and err mode for standalone failures. Each invocation had a fresh directory and empty tool history. The model saw command, status and actual output including replay hints. Temporary paths, IDs and durations vary.

The initial four-choice run showed a strong first-option bias. We added a second test on the same six failures without showing the choices. Only predefined literal replacements were eligible for application. Quotes and surrounding whitespace were tolerated. Unrecognized text left the failure intact. Model-generated code never ran. The second run checks a different skill on the same problems.

Each row totals all six attempts, including failures. Est. USD assumes a dedicated machine priced at **$0.20/hour**, a hypothetical rate. The model ran locally with **$0 in inference API fees**. We have no cloud invoice or power measurement. At a fixed hourly rate, the cost column scales directly with time. It provides no independent evidence of savings.

## Choose a patch

| Input | Passed | Follow-ups | Input tokens | Output tokens | Total tokens | Total seconds | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hemostat | 2/6 | 0 | 1,066 | 12 | 1,078 | 12.50 | 0.00069 |
| Unfiltered | 2/6 | 0 | 1,977 | 12 | 1,989 | 21.58 | 0.00120 |
| RTK | 1/6 | 1 | 1,788 | 14 | 1,802 | 19.59 | 0.00109 |

[Model replies, evidence and usage by attempt](choices.jsonl)

## Supply the replacement text

| Input | Passed | Follow-ups | Input tokens | Output tokens | Total tokens | Total seconds | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hemostat | 3/6 | 1 | 1,240 | 21 | 1,261 | 15.05 | 0.00084 |
| Unfiltered | 3/6 | 0 | 1,887 | 19 | 1,906 | 21.62 | 0.00120 |
| RTK | 2/6 | 3 | 2,817 | 23 | 2,840 | 32.20 | 0.00179 |

[Model replies, evidence and usage by attempt](literal.jsonl)

On settings.c all three open-ended replies supplied the correct field name but omitted the required trailing punctuation. All three failed the exact replacement rule. Accepting the field name alone would add one success to each arm. The token totals include the cost of follow-ups even if the repair still failed.

## How to interpret the numbers

- One observation per task and arm. Order was randomized and rotated in blocks of three so each arm went first, second and third twice. The same model ran requests sequentially, with temperature zero and prompt caching disabled. We excluded availability checks, pilot runs and model loading. The Linux VM was shared. Wall time is noisy and small differences are inconclusive.
- Each prompt allowed one MORE request to receive the original evidence. Follow-ups include the full prior conversation, new evidence and final reply. The server reported total input and generated tokens. Those counts include images where present. We verified zero cached prompt tokens.
- For multiple choice the score accepts a leading A through D with optional explanation. The scorer rejects answers that list multiple option letters. A guessed answer has a one-in-four chance on choice tasks. Six questions cannot establish a general ranking.
- Time starts at evidence preparation and includes model calls, retries and verification where applicable. Common fixture setup and server startup are excluded. The compact mode with the lowest token count can still lose information. Compare accuracy before judging efficiency.

[Per-task CSV](results.csv) · [Harness](repair.py) · [Model client](model.py) · [Aggregation and checks](report.py)

## Reproduce

The host was Linux x86-64 on an Intel Xeon Platinum 8573C with a four-CPU quota. We used Python 3.12.14 and Blood 0.0.22 release builds. We used GCC 14.2.0 and Node 24.22.3. For the extra-context request all arms rerun the same deterministic, local failing command unfiltered. Real agents can use recall instead.

Use [llama.cpp b13705](https://github.com/ggml-org/llama.cpp/releases/tag/b13705) and the two matching [Qwen3-VL-2B-Instruct GGUF files](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/tree/52d6c8ffea26cc873ac5ad116f8631268d7eb503). Start the loopback server, let it warm up, and leave it running for the trials.

```sh
llama-server -m Qwen3VL-2B-Instruct-Q4_K_M.gguf --mmproj mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf --host 127.0.0.1 --port 18755 -t 4 -np 1 -c 8192 --no-cache-prompt --cache-ram 0 --no-webui
```

Build from the project root with `blood build --release -o hemostat`. In a separate terminal with a fresh Python environment run the following from this directory.

```sh
python3 repair.py ../../hemostat /path/to/rtk --dry
python3 repair.py ../../hemostat /path/to/rtk > choices-new.jsonl
python3 repair.py ../../hemostat /path/to/rtk --literal > literal-new.jsonl
python3 report.py literal-new.jsonl --hourly 0.20
```

Hardware, library versions and floating-point differences can affect replies. Replace the hourly rate with your own cost assumption.
