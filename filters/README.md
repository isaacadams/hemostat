# Declarative filters

Python 3.11+ provides TOML and regular expression support for this optional frontend. It runs commands once via the local Blood binary, filters the saved output and keeps the replay ID and child status. Build with `blood build -o hemostat` first. For an existing stream, filter mode never executes the named command.

    python3 filters/rules.py list
    python3 filters/rules.py run gcc -fsyntax-only file.c
    make 2>&1 | python3 filters/rules.py filter make
    python3 filters/rules.py verify
    python3 filters/rules.py --config my-rules.toml verify

The [62 built-in definitions and 151 examples](builtin/) come unchanged from [RTK v1.4.0's Apache-2.0 CLI](https://github.com/rtk-ai/rtk/tree/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56/src/filters). See the [license](builtin/LICENSE). Verification uses the same trailing-newline normalization as RTK. The independent interpreter supports command matching and exclusions, ANSI stripping, replacements, conditional summaries, line filtering, truncation, head and tail limits and empty-output messages.

Only load trusted custom patterns. Python regex semantics and performance differ from Rust. Explicit configuration overrides definitions by name. First match wins in filename order. No project files are loaded automatically. Hemostat always merges stderr with stdout in run mode, regardless of filter_stderr. Above 16 MiB, run uses ordinary Hemostat replay and filter rejects the stream. An unmatched command uses normal Hemostat behavior or passes the stream through. The Blood binary's native filters run separately from this optional frontend. Do not assume a positive message means success. Check the exit code.
