"""Linux release comparison. Supply paths to old and new executables."""

import tempfile
import os, sys, time, random, json
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit("usage: python3 profile_cli.py OLD NEW")
executables = dict(zip(("old", "new"), map(os.path.abspath, sys.argv[1:])))
workdir = tempfile.TemporaryDirectory()
os.chdir(workdir.name)
Path("logs").mkdir(mode=0o700)
for name, content in {
    "normal": b"PASS compiled component_1234\n" * 100000
    + b"ERROR: exception\n   at server.js:47\n",
    "short": b"p\n" * 1000000 + b"last\n",
    "long": b"x" * 4000000 + b"\n",
    "tail": b"warning: first\n" * 50000 + b"errOR: missing\n",
    "empty": b"\n" * 2000000,
    "huge": b"\x00" * 17000000,
}.items():
    Path(name + ".log").write_bytes(content)
    Path("logs/" + name.ljust(12, "x")).write_bytes(content)
os.environ["HEMOSTAT_DIR"] = str(Path("logs").resolve())
logs = {
    s: "run -- cat " + s + ".log"
    for s in ["normal", "short", "long", "tail", "empty", "huge"]
}
logs.update(
    {
        "small": "run -- true",
        "range": "show shortxxxxxxx --lines 1:1",
        "search": "search normalxxxxxx exception",
        "raw": "show hugexxxxxxxx",
        "errors": "show tailxxxxxxxx --errors",
    }
)
out = os.open("/dev/null", os.O_WRONLY)
rng = random.Random(639)
for app, work in [("hemostat", logs)]:
    for case, cmd in work.items():
        rows = {v: [] for v in executables}
        for i in range(-1, int(os.getenv("N", "11"))):
            for v in rng.sample(list(rows), len(rows)):
                exe = executables[v]
                Path("out.png").unlink(missing_ok=True)
                before = set(Path("logs").glob("*"))
                t = time.perf_counter_ns()
                pid = os.posix_spawn(
                    exe,
                    [exe, *cmd.split()],
                    os.environ,
                    file_actions=[(os.POSIX_SPAWN_DUP2, out, k) for k in (1, 2)],
                )
                _, rc, usage = os.wait4(pid, 0)
                ms = (time.perf_counter_ns() - t) * 1e-6
                assert os.waitstatus_to_exitcode(rc) == (
                    2 if case == "bad-output" else 0
                ), (cmd, rc)
                for f in set(Path("logs").glob("*")) - before:
                    f.unlink()
                if i >= 0:
                    rows[v].append([round(ms, 3), usage.ru_maxrss])
        print(json.dumps(dict(app=app, case=case, runs=rows)), flush=True)
