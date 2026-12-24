# Native command filters

Choose the entry point that matches the job. The examples assume the executable is on your path.

| Goal | Command | Where the reply goes |
|---|---|---|
| Run once and keep a retrieval ID | `hemostat run -- npm test` | Preview and exit footer on stdout |
| Use a supported tool directly | `hemostat git diff` | Filtered stdout with a replay hint on stderr when the text changes |
| Choose a runner explicitly | `hemostat test -- ./ci-check`, `hemostat err -- make`, `hemostat summary -- ./build` | Same footer as run |
| Parse an existing stream | `hemostat pipe git-diff < build.patch` | Filtered stdout only |
| Select a filter from command words | `hemostat filter cargo test < cargo.log` | Filtered stdout only |
| Read a file | `hemostat smart src/main.rs` | Declaration outline and a retrieval hint if shortened |
| Preserve native stdin, stdout and stderr | `hemostat bypass -- git status --porcelain` or `hemostat proxy -- wc -l` | Inherited streams, no saved log or accounting |

For trusted shell syntax, use `hemostat summary --shell sh 'printf "%s\n" a b | wc -l'`. The explicit shell option also works with test and err. Never build shell scripts from untrusted input.

**Piped input** reaches the child directly. For example, `printf 'a\nb\n' | hemostat wc -l` prints 2. Filter and pipe consume stdin without running the named command or saving a log. A shell pipeline returns the last process status by default. Use the run form to retain the original command's exit status.

**Choosing a mode** affects what the agent sees. Test, lint and build outputs have separate limits for failure names, causes, supporting details and totals. Repeated excerpts carry counts. This keeps one long stack trace from pushing all later failures out of the response. Error mode suppresses ordinary warnings when it finds failures. Summary mode collapses whitespace and preserves diagnostics beyond the first 60 lines. Generic run previews keep line numbers, up to eight warnings or 32 early failure excerpts, and the final three lines. Specialist filters generally fall back to the input if the candidate body would be larger in bytes. This comparison excludes the retrieval hint. It does not guarantee fewer model tokens.

## Coverage against RTK 1.4.0

| Area | Native coverage | Limits |
|---|---|---|
| Execution | Arguments, inherited stdin, signal and exit status, merged byte replay, range retrieval, search, raw bypass | Run waits for completion. Use bypass for separate stderr or interactive tools. |
| System tools | read removes common comments and blank lines, smart extracts declarations, log groups duplicates, json minifies, wc runs natively. Pipe env prints variable names only. | Heuristic source handling can miss declarations or remove content inside multiline literals. No schema inference. |
| Files and search | ls, tree, find, fd, grep and rg fold consecutive repeated path prefixes. ast-grep also recognizes JSON matches. | Up to 120 rows. Search grouping expects file, line number and text. Some format flags bypass grouping. |
| Git | status sections, commit subjects, compact diff and show. gt uses raw mode. | Up to 200 rows. Diff context and metadata can be removed. Never apply filtered patches. Use bypass for machine-readable streams. |
| Tests | pytest, Bun, Deno, Rust, Go, CTest, PHPUnit, phpt, RSpec, Jest, Vitest, Playwright and others share markers, assertion, source, stack and totals extraction. | No guaranteed attribution to parallel workers. No exact RTK formatting, retry reconciliation or per-runner flag injection. |
| Builds and lint | npm, pnpm, yarn, Cargo, GCC, Clang, TSC, Gradle, Maven, make, Prisma, dotnet, mypy and others share diagnostic rules. php selects lint for -l, tests for PHPUnit and Pest, otherwise raw. | Specialized headings and localized output can escape detection. Compiler source context is bounded. |
| JSON and JSONL | Go test events, Cargo compiler messages, Vitest and Playwright reports, ESLint, Ruff, PHPStan, SQLFluff, golangci-lint, ast-grep and outdated package maps | Input must already be structured. Selective field extraction drops metadata. Nested children beyond depth 14 and rows beyond 48 are omitted. |
| Cloud and tables | gh, glab, aws, curl, wget, psql and package listings use table or JSON compaction. Docker and Kubernetes commands route by subcommand. | No cloud-specific API, download or SQL transformation. Use bypass for file transfers. |
| Optional filters | [Declarative rules](../filters/README.md) include a GCC example, `python3 filters/rules.py run gcc -fsyntax-only file.c`. | Python 3.11+ required for that separate frontend. |
| Integrations | [Usage, hooks and recall](usage.md) | See the integration-specific limits before enabling a hook. |

Native routing is in [filters.blood](../filters.blood). The implementation shares parsers between tool families. Support for a command name does not imply equivalence to its entire upstream adapter. Treat every preview as untrusted, potentially incomplete text. Always inspect the exit code. A raw fallback may contain terminal control sequences.

The preview, stdin filter and search limit is 16 MiB. Above it, command output is still saved and the replay hint goes to stderr. Use `hemostat show ID` for exact bytes, including binary data. The preview decodes invalid UTF-8 lossily.

## Verification

Run from the project root after building. The final command adds checks against 16 upstream fixtures from [the pinned RTK checkout](https://github.com/rtk-ai/rtk/tree/53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56).

```sh
blood check
blood lint
blood test
blood build -o hemostat
./tests/cli.sh
python3 tests/workflows.py
python3 tests/filters.py
python3 tests/filters.py /path/to/rtk
```

The upstream checks verify selected filenames, failure names, messages and counts. They print byte lengths to help investigate regressions. They do not compare the entire output to RTK, prove equal diagnostic quality, or measure AI accuracy.

## Wider corpus check

Run `python3 tests/corpus.py /path/to/rtk` with the pinned checkout. This checks all 214 files named `*_raw.*` under the upstream fixtures and 12 Go JSONL logs. It decompresses the two gzip files. Each input goes through a representative filter selected from its name, then separately through capture with cat and full replay. It checks for nonempty UTF-8 output on nonblank inputs and exact saved bytes. It never runs a command from a fixture. All 226 inputs passed locally. Only the 16 targeted tests above check specific diagnostic details. None of these checks certifies all RTK commands or their options.
