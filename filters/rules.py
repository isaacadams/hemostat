"""Optional RTK-compatible TOML filter frontend to Hemostat (Python 3.11+)."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")
LIMIT = 16 * 1024**2


def load(custom):
    definitions, cases = {}, {}
    files = sorted((ROOT / "builtin").glob("*.toml"))
    for path in files + ([custom] if custom else []):
        with path.open("rb") as file:
            data = tomllib.load(file)
        for name, rule in data["filters"].items():
            if "strip_lines_matching" in rule and "keep_lines_matching" in rule:
                raise ValueError(f"{name}: incompatible strip and keep rules")
            definitions[name] = rule
            cases[name] = data.get("tests", {}).get(name, [])
    return definitions, cases


def select(rules, argv):
    command = " ".join([os.path.basename(argv[0]), *argv[1:]])
    for rule in rules.values():
        if re.search(rule["match_command"], command) and not (
            "exclude_command" in rule and re.search(rule["exclude_command"], command)
        ):
            return rule


def apply(rule, text):
    lines = text.replace("\r\n", "\n").removesuffix("\n").split("\n") if text else []
    if rule.get("strip_ansi"):
        lines = [ANSI.sub("", line) for line in lines]
    for step in rule.get("replace", []):
        sub = re.compile(step["pattern"]).sub
        repl = re.sub(r"\$\{?(\w+)\}?", r"\\g<\1>", step["replacement"])
        lines = [sub(repl, line) for line in lines]
    if "match_output" in rule:
        blob = "\n".join(lines)
        for step in rule["match_output"]:
            if re.search(step["pattern"], blob) and not (
                "unless" in step and re.search(step["unless"], blob)
            ):
                return step["message"]
    for key, keep in [("strip_lines_matching", False), ("keep_lines_matching", True)]:
        if key in rule:
            patterns = list(map(re.compile, rule[key]))
            lines = [s for s in lines if any(p.search(s) for p in patterns) == keep]
    if "truncate_lines_at" in rule:
        n = rule["truncate_lines_at"]
        lines = [s if len(s) <= n else s[: max(0, n - 3)] + "..." for s in lines]
    if "head_lines" in rule or "tail_lines" in rule:
        h, t = rule.get("head_lines", 0), rule.get("tail_lines", 0)
        omitted = len(lines) - h - t
        if omitted > 0:
            lines = (
                lines[:h] + [f"... ({omitted} lines omitted)"] + lines[len(lines) - t :]
            )
    cap = rule.get("max_lines", len(lines))
    if len(lines) > cap:
        lines = lines[:cap] + [f"... ({len(lines) - cap} lines truncated)"]
    result = "\n".join(lines)
    return result if result.strip() else rule.get("on_empty", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="trusted additional TOML file")
    parser.add_argument("mode", choices=["verify", "list", "filter", "run"])
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    rules, cases = load(args.config)
    if args.mode == "list":
        for name, rule in rules.items():
            print(name, rule.get("description", ""))
        return 0
    if args.mode == "verify":
        total = failed = 0
        for name, tests in cases.items():
            for test in tests:
                total += 1
                if apply(rules[name], test["input"]).rstrip("\n") != test[
                    "expected"
                ].rstrip("\n"):
                    print(name, test["name"], file=sys.stderr)
                    failed += 1
        print(f"{total - failed}/{total} inline tests passed across {len(rules)} rules")
        return int(failed != 0 or not total)
    if not args.command:
        parser.error("a command is required")
    rule = select(rules, args.command)
    if args.mode == "filter":
        data = sys.stdin.buffer.read(LIMIT + 1)
        if len(data) > LIMIT:
            parser.error("input exceeds 16 MiB")
        if rule is None:
            sys.stdout.buffer.write(data)
        else:
            print(apply(rule, data.decode(errors="replace")))
        return 0
    exe = ROOT.parent / "hemostat"
    run = subprocess.run([exe, "run", "--", *args.command], stdout=subprocess.PIPE)
    footer = run.stdout.rstrip(b"\n").split(b"\n")[-1]
    match = re.fullmatch(
        rb"exit \d+ \| (\d+) bytes \| hemostat show ([A-Za-z0-9]{12})", footer
    )
    if rule and match and int(match[1]) <= LIMIT:
        raw = subprocess.run([exe, "show", match[2]], stdout=subprocess.PIPE)
        if raw.returncode == 0 and len(raw.stdout) == int(match[1]):
            print(apply(rule, raw.stdout.decode(errors="replace")))
            print(footer.decode())
            return run.returncode
    sys.stdout.buffer.write(run.stdout)
    return run.returncode


if __name__ == "__main__":
    sys.exit(main())
