# Declarative filters

Python 3.11+ provides TOML and regular expression support for this optional frontend. It runs commands once via the local Blood binary, filters the saved output and keeps the replay ID and child status. Build with `blood build -o hemostat` first. For an existing stream, filter mode never executes the named command.

    python3 filters/rules.py list
    python3 filters/rules.py run gcc -fsyntax-only file.c
    make 2>&1 | python3 filters/rules.py filter make
    python3 filters/rules.py verify
    python3 filters/rules.py --config my-rules.toml verify

The [62 built-in definitions and 151 examples](builtin/) come unchanged from [RTK v1.4.0's Apache-2.0 CLI](https://github.com/rtk-ai/rtk/tree/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/src/filters). See the [license](builtin/LICENSE). Verification uses the same trailing-newline normalization as RTK. The independent interpreter supports command matching and exclusions, ANSI stripping, replacements, conditional summaries, line filtering, truncation, head and tail limits and empty-output messages.

Only load trusted custom patterns. Python regex semantics and performance differ from Rust. Explicit configuration overrides definitions by name. First match wins in filename order. No project files are loaded automatically. Hemostat always merges stderr with stdout in run mode, regardless of filter_stderr. Above 16 MiB, run uses ordinary Hemostat replay and filter rejects the stream. An unmatched command uses normal Hemostat behavior or passes the stream through. The Blood binary's native filters run separately from this optional frontend. Do not assume a positive message means success. Check the exit code.

## Pipeline and project tools

    python3 filters/tools.py deps .
    python3 filters/tools.py methods
    python3 filters/tools.py pipeline --check gcc native/test
    python3 filters/tools.py pipeline gcc native/test < build.log
    python3 filters/tools.py session exported.jsonl
    python3 filters/tools.py discover exported.jsonl

Use up to 16 named filters in order. Prefix a Blood stdin filter with `native/`. Use `--config` for an explicit trusted TOML file. Stages transform text only. They cannot execute commands from the stream. Each input is limited to 16 MiB. Review the raw log before acting on a shortened result.

Dependency summaries list direct package names or group names in package.json, pyproject.toml, Cargo.toml and composer.json. Session reads an explicitly supplied local JSONL export with Bash or RunCommand tool-use blocks. It reports wrapped, eligible and unsupported counts. Discover lists missed opportunities grouped by executable using the native rewrite policy. Avoid running it on sensitive exports on shared systems as each candidate passes through local process arguments. No history is uploaded, no commands from the file run, and no projected savings are invented.

## Calling the companion through the CLI

The Linux executable can launch these helpers when the trusted `filters/` directory is installed beside it and /usr/bin/python3 is at least 3.11. Keep both in a directory writable only by trusted users. The native capture, replay and agent hooks remain independent.

    hemostat rules list
    hemostat verify
    hemostat deps .
    hemostat pipeline --check gcc native/test
    hemostat session exported.jsonl
    hemostat learn exported.jsonl --minimum 2
    hemostat cc-economics daily.json --period monthly --per-million 3.00

Learn looks for recurring changes in option names on adjacent failures and successful retries of the same program within a session. It omits option values and positional arguments. Patterns are suggestions only. No configuration is written. The economics command aligns a ccusage daily JSON export (date and totalCost) with local gain estimates by day, Monday-based week or month. Use matching UTC dates and project scope. The optional USD input price per million estimates the hypothetical value of reduced context. Actual invoices depend on model, caching, retries and output. Missing data stays null.
