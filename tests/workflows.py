"""Black-box tests for command equivalence, filter boundaries and replay."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess as sp

EXE = Path(__file__).resolve().parents[1] / "hemostat"


def call(*args, status=0):
    result = sp.run([EXE, *args], capture_output=True, timeout=20)
    assert result.returncode == status, (args, result.returncode, result.stderr[:100])
    return result.stdout


def capture(*args, status=0):
    summary = call("run", "--", *args, status=status)
    key = summary.split()[-1].decode("ascii")
    assert key.isalnum() and len(key) == 12
    return key, summary


def concurrent(i):
    args = [
        "printf",
        "%s\\n",
        str(i),
        "",
        "tab\there",
        "space here",
        "*",
        "-x",
        "β",
        "'quote'",
    ]
    key, _ = capture(*args)
    assert call("show", key) == sp.check_output(args)
    return key


with TemporaryDirectory() as tmp:
    os.environ["HEMOSTAT_DIR"] = str(Path(tmp) / "private logs")
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert len(set(pool.map(concurrent, range(16)))) == 16

    key, _ = capture("sh", "-c", "printf early; exit 7", status=7)
    assert call("show", key) == b"early"
    capture("sh", "-c", "kill -TERM $$", status=143)
    key, _ = capture("true")
    assert call("show", key) == b""
    call("show", key, "--lines", "1:1", status=1)

    payload = Path(tmp) / "input"

    def feed(data):
        payload.write_bytes(data)
        key, summary = capture("cat", str(payload))
        assert call("show", key) == data
        return key, summary

    key, _ = feed(b"a\r\n\r\nlast\r")
    assert call("show", key, "--lines", "1:3") == b"1 | a\n2 | \n3 | last\n"
    key, _ = feed(b"\n" * 1000000 + b"last")
    assert call("show", key, "--lines", "1000001:1000001") == b"1000001 | last\n"
    key, summary = feed(b"error: " + b"x" * 192 + "🍅".encode() + b"\xff\n")
    assert "…" in summary.decode() and b"\xff" not in summary
    key, _ = feed(b"Error: repeated\n" * 10000)
    expected = b"".join(f"{i} | Error: repeated\n".encode() for i in range(1, 10001))
    assert call("show", key, "--errors") == call("search", key, "repeated") == expected
    key, summary = feed(b"\x1b[31mERROR: timeout\x1b[0m\n" + b"\n" * 10)
    assert summary.startswith(b"1 | ERROR: timeout\n")
    key, summary = feed(b"a" * (16 * 1024 * 1024))
    assert b"16777216 bytes" in summary
    print("Command, replay, filter and size boundary tests passed")
