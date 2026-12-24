import sys
import subprocess as sp, os, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as home:
    os.environ["HEMOSTAT_DIR"] = home
    for f in sorted((Path(sys.argv[1]) / "tests/fixtures").glob("*test*raw.txt")):
        if f.stat().st_size > 2000000:
            continue
        r = sp.run(
            [
                Path(__file__).resolve().parents[1] / "hemostat",
                "run",
                "--",
                "cat",
                str(f),
            ],
            capture_output=True,
        )
        assert r.returncode == 0 and r.stdout
        out = sp.check_output(
            [
                Path(__file__).resolve().parents[1] / "hemostat",
                "show",
                r.stdout.split()[-1],
            ]
        )
        assert out == f.read_bytes()
        print(f.name, len(out), len(r.stdout))
