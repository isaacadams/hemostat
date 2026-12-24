"""Integration coverage for usage, replay accounting and host-specific rewrites."""

import concurrent.futures
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile

exe = Path(__file__).resolve().parents[1] / "hemostat"


def run(*args, cwd=None, data=None, status=0):
    result = sp.run([exe, *args], input=data, capture_output=True, cwd=cwd, timeout=20)
    assert result.returncode == status, (args, result.returncode, result.stderr[:400])
    return result.stdout


def hook(host, payload):
    return run("hook", host, data=json.dumps(payload).encode())


def gain(*args):
    return json.loads(run("gain", "--format", "json", *args))["output_accounting"]


def estimate(data):
    return (len(data) + 3) // 4


with tempfile.TemporaryDirectory() as temp:
    directory = Path(temp) / "private logs"
    os.environ["HEMOSTAT_DIR"] = str(directory)
    assert gain()["captures"] == 0
    raw = b"PRIVATE-argument\nfoo\nbar\n"
    first = run("run", "--", "printf", "%s", raw)
    key = first.split()[-1].decode()
    calls = [
        run("show", key),
        run("show", key),
        run("search", key, "foo"),
        run("show", key, "--lines", "1:2"),
        run("search", key, "absent", status=1),
    ]
    assert calls[:2] == [raw, raw]
    totals = gain(key)
    assert totals["initial_bytes"] == len(raw)
    assert totals["preview_bytes"] == len(first)
    assert totals["retrieved_bytes"] == sum(map(len, calls))
    assert (
        totals["net_saved_tokens"]
        == estimate(raw) - estimate(first) - sum(map(estimate, calls))
        < 0
    )
    assert totals["recall_events"] == len(calls)
    assert totals["unattributed_recall_events"] == 0
    assert totals["measurement_complete"]
    ledger = directory / ".usage.jsonl"
    assert ledger.stat().st_mode & 0o777 == 0o600
    assert b"PRIVATE-argument" not in ledger.read_bytes()
    before = ledger.read_bytes()
    assert b"printf" in run("history")
    assert ledger.read_bytes() == before

    run("run", "--", "false", status=1)
    assert gain()["failures"] == 1
    run("show", key, cwd=temp)
    local = json.loads(run("history", "--project", "--json", cwd=temp))
    assert len(local["events"]) == 1
    assert local["output_accounting"]["unattributed_recall_events"] == 1
    assert not local["output_accounting"]["measurement_complete"]

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda _: run("show", key), range(32)))
    assert gain()["recall_events"] == len(calls) + 33
    assert len(json.loads(run("history", "--json"))["events"]) == len(calls) + 35

    assert run("recall", key[:8], "--full") == raw
    assert run("recall", key, "--from", "2", "--lines", "1") == b"foo\n"
    assert run("recall", key, "--grep", "bar") == b"bar\n"
    assert run("recall", key, "--grep", "absent") == b""
    assert key.encode() in run("recall", "--list")
    assert gain(key)["recall_events"] == len(calls) + 37
    run("recall", key, "--lines", "0", status=125)
    for name in ["uniqueABC123", "uniqueABC456"]:
        (directory / name).write_bytes(b"first\r\nlast\xff")
    run("recall", "unique", status=125)
    assert run("recall", "uniqueABC123", "--from", "2") == b"last\xff"
    assert run("recall", "uniqueABC456", "--grep", "first") == b"first\r\n"

    for period in ["--daily", "--weekly", "--monthly"]:
        report = json.loads(run("gain", period, "-f", "json"))
        assert sum(row["captures"] for row in report["periods"].values()) == 2
        assert (
            sum(row["net_saved_tokens"] for row in report["periods"].values())
            == report["output_accounting"]["net_saved_tokens"]
        )
        assert (
            run("gain", period, "-f", "csv").splitlines()[-1].startswith(b"total,2,1,")
        )
    assert run("rewrite", "--", "git status") == b"hemostat git status\n"
    assert run("rewrite", "cargo", "test") == b"hemostat cargo test\n"
    for cmd in [
        "git status --porcelain",
        "git status | cat",
        "git status; ls",
        "hemostat git status",
        "git push",
        "pytest > test",
        "ls $(whoami)",
        "ls \n",
        "ls *.png",
    ]:
        assert not run("rewrite", cmd, status=1)
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": "git status", "timeout": 12},
    }
    response = json.loads(hook("claude", payload))["hookSpecificOutput"]
    assert response["updatedInput"] == {"command": "hemostat git status", "timeout": 12}
    assert "permissionDecision" not in response
    assert not hook("codex", payload)
    payload["permission_mode"] = "default"
    del payload["tool_input"]["timeout"]
    advisory = json.loads(hook("codex", payload))
    assert (
        set(advisory) == {"systemMessage"} and "hemostat" in advisory["systemMessage"]
    )
    for host in ["codex", "claude"]:
        assert b"permissionDecision" not in hook(host, payload)
    payload["tool_input"]["command"] = "git push"
    assert not hook("codex", payload)
    payload["tool_input"]["command"] = "pytest"
    payload["tool_name"] = "RunCommand"
    assert b"permissionDecision" not in hook("trae", payload)
    assert (
        json.loads(hook("trae", payload))["hookSpecificOutput"]["updatedInput"][
            "command"
        ]
        == "hemostat pytest"
    )
    for bad in [
        b"{",
        b"\xff",
        b'{"tool_name":"Bash","tool_input":{"command":"ls","command":"git status"}}',
        b" " * 262145,
    ]:
        assert not run("hook", data=bad)
    for host in ["claude", "codex", "trae"]:
        assert (
            json.loads(run("init", host))["hooks"]["PreToolUse"][0]["hooks"][0][
                "command"
            ]
            == "hemostat hook " + host
        )
    for shell in ["bash", "zsh"]:
        sp.run(["bash", "-n"], input=run("init", shell), check=True)
    assert b"PRIVATE-argument" not in ledger.read_bytes()

    # Sunday to Monday, across a month and a year. Reads belong to the day
    # that they occur, even when the capture happened earlier.
    events = list(map(json.loads, before.splitlines()))[:2]
    events[0]["utc_s"] = 1704067199
    events[1]["utc_s"] = 1704067200
    ledger.write_text("".join(json.dumps(e) + "\n" for e in events))
    for flag, days in [
        ("-d", ["2023-12-31", "2024-01-01"]),
        ("-w", ["2023-12-25", "2024-01-01"]),
        ("-m", ["2023-12", "2024-01"]),
    ]:
        buckets = json.loads(run("gain", flag, "--json"))["periods"]
        assert list(buckets) == days
        assert buckets[days[0]]["captures"] == buckets[days[1]]["recall_events"] == 1
        assert buckets[days[1]]["measurement_complete"]
        assert buckets[days[1]]["net_saved_tokens"] == -estimate(raw)
    ledger.write_bytes(b"truncated")
    run("gain", status=125)

    # A bad journal must never change command status or write through a link.
    protected = Path(temp) / "protected"
    protected.write_bytes(b"unaltered")
    ledger.rename(directory / ".archive")
    ledger.symlink_to(protected)
    run("run", "--", "false", status=1)
    run("gain", status=125)
    assert protected.read_bytes() == b"unaltered"

print("Usage, project scope, concurrent replay and rewrite checks passed")

with tempfile.TemporaryDirectory() as temp:
    os.environ["HEMOSTAT_DIR"] = temp
    raw = b"\x1b[31merror: missing\x1b[0m\x07"
    reply = run("err", "--", "printf", "%s", raw)
    assert reply.startswith(b"error: missing\nexit 0 | "), reply
    key = reply.split()[-1].decode()
    assert gain(key)["preview_bytes"] == len(reply)
    assert run("show", key) == raw
    rows = "Error: 雨\r\nError: 雨\nfine\nError: 雨".encode()
    assert run("pipe", "log", data=rows).startswith("[x3] Error: 雨\n".encode())
