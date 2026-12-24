# Moving from RTK 1.4.0

This inventory covers the 95 entries in the Linux release's top-level help. A route means Hemostat handles a related workflow. It does **not** imply flag compatibility, the same token savings, or identical output. Use the help for each tool when migrating scripts. All command names below refer to RTK. See the [native filter guide](filters.md), [usage and hooks](usage.md) and [optional frontend](../filters/README.md).

| Workflow | Commands | Hemostat behavior |
|---|---|---|
| Capture and streams | run err test summary bypass pipe help | Native argv capture, named filters and shell-free piping. Explicit shell for err, test and summary. Bypass preserves streams without accounting. |
| Navigation and text | ls tree read smart json find diff log grep rg ast-grep wc | Native grouped paths, text outlines, JSON compaction, diff filtering and duplicate counts. No schema extraction. wc passes through. |
| Repositories | git gh glab gt | Selected git status, log and diff summaries. CLI tables for gh and glab. gt passes through. |
| Cloud and transport | aws psql docker kubectl oc wget curl | Shared text and structured filters. No forced output format. Use bypass for binary data. |
| JS tools | pnpm jest vitest prisma tsc ng next prettier playwright npm npx bun bunx | Shared test, lint, build, package and structured report parsers. No automatic tool downloads by Hemostat. |
| Other ecosystems | dotnet ctest nix cargo ruff sqlfluff pytest mypy php phpunit phpstan pest paratest ecs pint phpt rake rubocop rspec pip uv deno go sbt golangci-lint gradlew mvn mvnd | Shared native routing. No guarantee of runner-specific behavior such as .NET binlog ingestion, automatic JSON flags or lossless formatting. |
| Ledger and shell | gain recall init rewrite hook | Native. Local ID and prefix lookup, literal matching and ranges. UTC periods and byte-derived estimates. Manual installation. Restricted host and shell support. |
| Optional project commands | deps env format lint config | Python 3.11+ and the companion files required. Manifest summaries, environment **names only**, project checker selection and read-only config. |
| Optional filtering | pipeline methods verify | Named stateless stages and TOML test verification. No support for RTK's full pipeline grammar or hook integrity checks. |
| Optional reporting | session discover learn cc-economics | Explicit local JSONL or ccusage exports. No automatic history discovery or editing of agent rules. |
| No equivalent | plugins tasks telemetry llm-proxy trust untrust hook-audit | No RTK plugin ABI, delegated tasks, telemetry, model proxy, project trust registry or hook audit ledger. Project-local rules are never automatically loaded. |

### Checker selection

Run `hemostat format` or `hemostat lint` only in a trusted project. Checkers may load project configuration and plugins. Both look in the current directory for a Python manifest first, then package.json. They use installed executables on PATH. Python defaults to Ruff, with Black selected for formatting when pyproject.toml declares tool.black. JavaScript defaults to Prettier and ESLint. The default target is the current directory. Extra arguments go directly to the selected tool and may change files if you request a fix mode. Neither command fetches missing packages.

### What the tests establish

The [CI workflow](../.github/workflows/check.yml) checks the same pinned upstream revision each run. Tests separately cover 151 inline TOML examples across 62 definitions, specific diagnostic information in 16 examples, 226 inputs for basic filtering and exact replay, argument handling, shell rewrites, and accounting. The fixture sets overlap. These numbers cannot be added to derive a parity percentage.
