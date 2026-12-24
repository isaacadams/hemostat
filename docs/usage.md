# Local usage and command integrations

## Count the cost of a follow-up

```sh
hemostat run -- pytest -q
hemostat recall --list
hemostat recall --from 10 --lines 20 --grep Assertion
hemostat gain
hemostat history --json --project
```

Use an exact ID or a unique prefix after `recall` to select a specific capture. An omitted ID selects the most recently modified log, which may belong to another parallel task. Ambiguous prefixes fail. `recall --list` lists log names, raw byte counts and modification times in Unix nanoseconds. Plain `recall` and `--full` both replay the entire original output, including binary bytes and terminal control codes. Redirect untrusted output to a file. The optional line window starts at 1, takes at most `--lines N` source lines and then matches `--grep TEXT` as a case-sensitive literal. These filters preserve line endings and apply up to 16 MiB. For numbered diagnostics use `show ID --errors` or `search ID TEXT`.

`gain [ID] [--history] [--project] [--format json]` reports capture bytes, emitted preview bytes, command duration, failure counts and retrieval bytes. `history` is short for `gain --history`. `--json` is short for `--format json`. The project filter uses the exact resolved working directory of **each event**. A read with no corresponding capture in scope counts as unattributed and clears the measurement-complete flag. That flag describes linkage within the available journal only.

Group events by UTC day, Monday-start week or month with --daily, --weekly or --monthly. Use --format csv for period rows plus the total, or --format json to include a periods object. Each read counts against the time when it occurred.

Every completed read counts, including repeated reads and empty search results. Net estimated tokens saved equals the raw estimate minus the initial reply estimate minus all retrieved estimates. Each message is rounded up to one token per four bytes, following RTK's output accounting convention. A negative number means you requested more estimated output than the original. This measure excludes prompts, history, reasoning, cache discounts, model responses and provider billing. Use model usage records for task-level measurements.

Each recorded command or replay adds one locked event to `.usage.jsonl` beside the logs. This private file stores a capture ID, executable basename, exit status, sizes, elapsed time, wall time, read flag and a hash of the working directory. Arguments and output are excluded. The raw logs themselves can contain secrets. The ledger remains until you remove it. Archive or move it between runs before reaching 64 MiB. Recording failures warn without overriding exit status. Existing captures from earlier versions have no initial usage records. Stateless stdin-only `filter` and `pipe` do not create captures or events.

## Shell helpers

```sh
hemostat init bash
hemostat init zsh
```

Both commands print function definitions for review. Source the reviewed definitions to use `hs COMMAND ...`, `htest COMMAND ...`, `hgit SUBCOMMAND ...` and `hgain`. No shell files are edited. Existing program names keep their normal behavior.

## Agent hooks

```sh
hemostat rewrite 'git status'
hemostat init claude
hemostat init codex
hemostat init trae
```

The first command prints a supported rewrite and exits 0, or returns 1 without output if no rewrite applies. It never executes the input or grants permission. The other commands print JSON snippets. Review and merge a snippet into the corresponding host's hook configuration only if you want automatic rewriting. Use a trusted absolute executable path for the hook and put the same trusted executable on the agent's PATH. Remove that entry to disable it. No global files are modified.

`hemostat hook HOST` reads up to 256 KiB of PreToolUse JSON from stdin. The default host is Claude. The Claude Bash and Trae RunCommand adapters preserve other tool input fields and omit a permission decision. The Codex adapter only emits an advisory system message in default permission mode. It leaves the original command intact because Codex requires an explicit grant for automatic replacement. No adapter grants permission. Host approvals may evaluate the wrapped command differently. Leave the hook disabled if that conflicts with your approval rules.

The [rewrite allowlist](../hooks.blood) covers simple direct commands including Git inspection, several test runners, builds, linters and searches. Nested wrappers, shell operators, quoted words, assignments before a command, substitutions, globbing and unsupported commands pass through unchanged. The hook emits no response on malformed input or a nonmatch. These adapters have protocol-level tests. Live installation, full RTK host coverage, permission-file evaluation and rewrite of shell chains remain outside this implementation.
