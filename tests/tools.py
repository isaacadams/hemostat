"""Optional project tools do not execute commands from transcripts or pipelines."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(__file__).resolve().parents[1] / "filters" / "tools.py"
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)

    def run(*args, data=b"", ok=True):
        proc = subprocess.run(
            [sys.executable, script, *args],
            cwd=root,
            input=data,
            capture_output=True,
            timeout=10,
        )
        assert (proc.returncode == 0) == ok, proc.stderr
        return proc.stdout

    assert len(json.loads(run("methods"))) >= 62
    (root / "package.json").write_text('{"dependencies":{"module":"secret"}}')
    assert json.loads(run("deps")) == {"package.json/dependencies": ["module"]}
    (root / "pyproject.toml").write_text(
        '[project]\ndependencies=["pkg @ https://invalid"]'
    )
    assert b"invalid" not in run("deps")
    export = root / "history"
    export.write_text(
        "\n".join(
            json.dumps(
                {"message": {"content": [{"name": "Bash", "input": {"command": cmd}}]}}
            )
            for cmd in [
                "git status",
                "hemostat git status",
                "git status; touch side_effect",
            ]
        )
    )
    assert json.loads(run("session", export))["counts"] == {
        "wrapped": 1,
        "unsupported": 1,
        "eligible": 1,
    }
    assert json.loads(run("discover", export)) == {"git": 1}
    assert not (root / "side_effect").exists()
    run("pipeline", "--check", "gcc", "native/test")
    run("pipeline", "native/no-such-tool", ok=False)
    assert (
        run("pipeline", "gcc", data=b"In file included from test.h\nerror: test\n")
        == b"error: test"
    )
    assert b"test" in run("pipeline", "gcc", "native/test", data=b"error: test\n")
    print("Pipeline, manifest and transcript checks passed")
    import os

    os.environ["HEMOSTAT_DIR"] = str(root / "logs")
    rows = []
    for i in range(4):
        option = "--sttaus" if i % 2 == 0 else "--status"
        rows.extend(
            [
                {
                    "type": "tool_use",
                    "id": str(i),
                    "name": "Bash",
                    "input": {"command": f"check {option}=secret"},
                },
                {"type": "tool_result", "tool_use_id": str(i), "is_error": i % 2 == 0},
            ]
        )
    export.write_text(json.dumps({"message": {"content": rows}}))
    corrections = run("learn", export)
    assert b"secret" not in corrections and json.loads(corrections) == [
        dict(program="check", before=["--sttaus"], after=["--status"], count=2)
    ]
    export.write_text(
        json.dumps(
            {
                "daily": [
                    {"date": "2026-02-01", "totalCost": 1.52},
                    {"date": "2026-02-02", "totalCost": 1.48},
                ]
            }
        )
    )
    costs = json.loads(run("cc-economics", export, "--period", "monthly"))
    assert costs[0] == dict(
        period="2026-02",
        reported_usd="3.00",
        estimated_net_tokens=None,
        hypothetical_usd=None,
    )
    run("cc-economics", export, "--per-million", "-1", ok=False)
    exe = script.parents[1] / "hemostat"

    def dispatch(*argv):
        return subprocess.check_output([exe, *argv], cwd=root, timeout=10)

    assert dispatch("deps") == run("deps")
    assert dispatch("rules", "list").startswith(b"ansible")
    assert b"151/151" in dispatch("verify")
    print("Companion CLI checks passed")
    os.environ["HS_TEST_NAME"] = "must-not-leak"
    assert json.loads(dispatch("env", "HS_TEST_")) == ["HS_TEST_NAME"]
    assert json.loads(dispatch("config"))["builtins"] == 62
    assert dispatch("help") == dispatch("--help")
    for name in ("ruff", "black", "eslint", "prettier"):
        program = root / name
        program.write_text('#!/bin/sh\nprintf "%s\\n" "$0 $*"\n')
        program.chmod(0o700)
    os.environ["PATH"] = str(root) + os.pathsep + os.environ["PATH"]
    assert b"ruff check src" in dispatch("lint", "src")
    assert b"ruff format --check ." in dispatch("format")
    (root / "pyproject.toml").write_text("[tool.black]")
    assert b"black --check ." in dispatch("format")
    (root / "pyproject.toml").rename(root / "python-example.toml")
    assert b"eslint ." in dispatch("lint")
    assert b"prettier --check ." in dispatch("format")
