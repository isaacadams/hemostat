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
