"""Smoke-test RTK's raw examples without ever executing a fixture as a command."""

from pathlib import Path
import gzip
import os
import subprocess as sp
import sys
import tempfile

exe = Path(__file__).resolve().parents[1] / "hemostat"
root = Path(sys.argv[1]).resolve() / "tests/fixtures"
examples = sorted([*root.rglob("*_raw.*"), *root.glob("go_test_pipe/*.jsonl")])
assert len(examples) == 226, len(examples)


def route(path):
    folder = path.parent.name
    if folder == "diff":
        return ["git", "diff"]
    if folder == "git":
        return ["git", "ls-tree"]
    if folder == "posthook":
        return ["read"]
    if folder == "go_test_pipe":
        return ["go", "test"]
    name = path.stem.split("_")
    tool = {"ast": "ast-grep", "golangci": "golangci-lint"}.get(name[0], name[0])
    return [tool, *name[1:3]]


with tempfile.TemporaryDirectory() as work:
    os.environ["HEMOSTAT_DIR"] = work
    before = after = 0
    for path in examples:
        data = path.read_bytes()
        if path.suffix == ".gz":
            data = gzip.decompress(data)
        assert len(data) <= 16 * 1024**2
        result = sp.check_output([exe, "filter", *route(path)], input=data, timeout=20)
        result.decode("utf-8")
        if data.strip():
            assert result.strip(), path
        before += len(data)
        after += len(result)
        preview = sp.check_output([exe, "run", "--", "cat"], input=data, timeout=20)
        key = preview.split()[-1]
        assert sp.check_output([exe, "show", key], timeout=20) == data, path
    print(
        f"{len(examples)} filter and replay smoke tests passed. Bytes {before} to {after}."
    )
