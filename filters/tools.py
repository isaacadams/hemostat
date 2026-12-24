"""Opt-in project and pipeline helpers. Never execute commands found in input."""

import argparse
import os
import shutil
from decimal import Decimal, InvalidOperation
from analytics import corrections, economics
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tomllib
from rules import LIMIT, ROOT, apply, load

EXE = ROOT.parent / "hemostat"


def read(path):
    with path.open("rb") as f:
        return bounded(f).decode("utf8")


def bounded(file):
    data = file.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("input exceeds 16 MiB")
    return data


def deps(root):
    """Read only known manifests directly below the specified directory."""
    out = {}
    for name, fields in {
        "package.json": (
            "dependencies",
            "devDependencies",
            "peerDependencies",
            "optionalDependencies",
        ),
        "Cargo.toml": ("dependencies", "dev-dependencies", "build-dependencies"),
        "composer.json": ("require", "require-dev"),
        "pyproject.toml": (
            "project.dependencies",
            "project.optional-dependencies",
            "tool.poetry.dependencies",
            "build-system.requires",
            "dependency-groups",
        ),
    }.items():
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        data = (json.loads if name.endswith("json") else tomllib.loads)(read(path))
        for field in fields:
            value = data
            for part in field.split("."):
                value = value.get(part, {}) if isinstance(value, dict) else {}
            if value:
                # Do not emit registry URLs or inline credentials from lockfiles.
                names = (
                    sorted(value)
                    if isinstance(value, dict)
                    else [s.split("@")[0].strip() for s in value if isinstance(s, str)]
                )
                out[f"{name}/{field}"] = names
    return out


def calls(source):
    for raw in source.splitlines():
        if not raw.strip():
            continue
        record = json.loads(raw)
        msg = record.get("message", record)
        if not isinstance(msg, dict):
            continue
        blocks = msg.get("content", [msg])
        if not isinstance(blocks, list):
            continue
        for block in blocks:
            if not isinstance(block, dict) or block.get("name") not in (
                "Bash",
                "RunCommand",
            ):
                continue
            args = block.get("input", {})
            cmd = args.get("command") if isinstance(args, dict) else None
            if isinstance(cmd, str) and cmd:
                yield cmd


def session(source):
    outcomes = Counter()
    missed = Counter()
    for cmd in calls(source):
        if cmd.split()[:1] == ["hemostat"]:
            outcomes["wrapped"] += 1
        elif (
            len(cmd) > 8192
            or not cmd.isascii()
            or not all(
                c
                in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _-.:=/+,@"
                for c in cmd
            )
        ):
            outcomes["unsupported"] += 1
        else:
            # Reuse the native rewrite policy. No shell or child command is run.
            result = subprocess.run([EXE, "rewrite", "--", cmd], capture_output=True)
            if result.returncode == 0:
                missed[cmd.split()[0]] += 1
                outcomes["eligible"] += 1
            elif result.returncode == 1:
                outcomes["unsupported"] += 1
            else:
                raise ValueError("rewrite failed")
    return {"counts": dict(outcomes), "missed_by_program": dict(missed)}


def pipeline(stages, rules, stream, check):
    if not 1 <= len(stages) <= 16:
        raise ValueError("expected 1 to 16 stages")
    for name in stages:
        if name.startswith("native/"):
            mode = name.removeprefix("native/")
            if not mode or mode.startswith("-"):
                raise ValueError("invalid native filter")
            subprocess.run(
                [EXE, "pipe", mode], input=b"", stdout=subprocess.DEVNULL, check=True
            )
        elif name not in rules:
            raise ValueError(f"unknown stage {name!r}")
    if check:
        return
    data = bounded(stream)
    for name in stages:
        if name.startswith("native/"):
            data = subprocess.check_output(
                [EXE, "pipe", name.split("/", 1)[1]], input=data
            )
        else:
            data = apply(rules[name], data.decode("utf8")).encode()
        if len(data) > LIMIT:
            raise ValueError("pipeline stage exceeds 16 MiB")
    sys.stdout.buffer.write(data)


def checker(mode, argv):
    """Use installed tools only. Never install packages or interpret shell input."""
    py = Path("pyproject.toml")
    js = Path("package.json")
    python = (
        py.is_file()
        or Path("setup.cfg").is_file()
        or Path("requirements.txt").is_file()
    )
    if python:
        black = py.is_file() and "black" in tomllib.loads(read(py)).get("tool", {})
        commands = {
            "lint": ["ruff", "check"],
            "format": ["black", "--check"] if black else ["ruff", "format", "--check"],
        }
    elif js.is_file():
        commands = {"lint": ["eslint"], "format": ["prettier", "--check"]}
    else:
        raise ValueError("no Python or JavaScript manifest found")
    cmd = commands[mode]
    if not shutil.which(cmd[0]):
        raise ValueError(f"{cmd[0]} must be installed on PATH")
    code = subprocess.call([EXE, "run", "--", *cmd, *(argv or ["."])])
    return code if code >= 0 else 128 - code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(required=True, dest="mode")
    commands.add_parser("deps").add_argument(
        "root", type=Path, nargs="?", default=Path.cwd()
    )
    commands.add_parser("env").add_argument("prefix", nargs="?", default="")
    commands.add_parser("config")
    for name in ("lint", "format"):
        commands.add_parser(name)
    learn = commands.add_parser("learn")
    learn.add_argument("export", type=Path)
    learn.add_argument("--minimum", type=int, default=2)
    econ = commands.add_parser("cc-economics")
    econ.add_argument("export", type=Path)
    econ.add_argument(
        "--period", choices=("daily", "weekly", "monthly"), default="daily"
    )
    econ.add_argument("--per-million", type=Decimal)
    for mode in ("session", "discover"):
        commands.add_parser(mode).add_argument("export", type=Path)
    for mode in ("pipeline", "methods"):
        c = commands.add_parser(mode)
        c.add_argument("--config", type=Path)
        if mode == "pipeline":
            c.add_argument("--check", action="store_true")
            c.add_argument("stages", nargs="+")
    if sys.argv[1:2] in (["lint"], ["format"]) and sys.argv[2:3] not in (
        ["-h"],
        ["--help"],
    ):
        sys.exit(checker(sys.argv[1], sys.argv[2:]))
    args = p.parse_args()
    if args.mode == "env":
        result = sorted(name for name in os.environ if name.startswith(args.prefix))
    elif args.mode == "config":
        result = {
            "log_dir": os.environ.get("HEMOSTAT_DIR", str(Path.home() / ".hemostat")),
            "filter_dir": str(ROOT),
            "max_filter_bytes": LIMIT,
            "builtins": len(load(None)[0]),
            "token_estimate": "ceil(bytes/4)",
            "captures_stdin": False,
        }
    elif args.mode == "deps":
        result = deps(args.root)
    elif args.mode == "learn":
        result = corrections(read(args.export), args.minimum)
    elif args.mode == "cc-economics":
        result = economics(json.loads(read(args.export)), args.period, args.per_million)
    elif args.mode in ("session", "discover"):
        result = session(read(args.export))
        if args.mode == "discover":
            result = result["missed_by_program"]
    else:
        rules, _ = load(args.config)
        if args.mode == "pipeline":
            return pipeline(args.stages, rules, sys.stdin.buffer, args.check)
        result = {name: rule.get("description", "") for name, rule in rules.items()}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        TypeError,
        InvalidOperation,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        sys.exit(str(error))
