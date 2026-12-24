"""Apply an AI-selected literal patch, then run the real check again."""

import os, sys, subprocess, tempfile, time, random, json, re
from pathlib import Path
from model import text, solve, choice, literal

hemo, rtk = [Path(s).resolve() for s in sys.argv[1:3]]
# Buggy source, command, runner, replacement choices and oracle.
cases = [
    (
        "billing.c",
        "int amount_due(int invoice_total) { return INVOICE; }\n",
        "gcc -fsyntax-only billing.c",
        "gcc",
        "INVOICE",
        ["invoice_cost", "invoice_total", "amount", "charge"],
        "B",
    ),
    (
        "test_refund.py",
        "import unittest\nclass Ledger(unittest.TestCase):\n def test_refund(self): self.assertEqual(217 - 65, 111)\n"
        + "".join(
            f" def test_ok_{i}(self): self.assertTrue(True)\n" for i in range(15)
        ),
        "python3 -B -m unittest -v test_refund",
        "test",
        "111",
        ["152", "217", "65", "144"],
        "A",
    ),
    (
        "rates.py",
        "rates = {'eur': 4, 'jpy': 1, 'gbp': 7, 'usd': 8}\nfor i in range(30): print('loaded zone',i,flush=True)\nassert rates['unknown'] == 7, 'use gbp'\n",
        "python3 rates.py",
        "err",
        "unknown",
        ["usd", "eur", "jpy", "gbp"],
        "D",
    ),
    (
        "check.js",
        "const assert=require('node:assert/strict');\nfor(let i=0;i<20;i++) console.log('checked',i);\nassert.equal('BLOOD'.toLowerCase(), 'old');\n",
        "node check.js",
        "err",
        "old",
        ["BLOOD", "Blood", "blood", "red"],
        "C",
    ),
    (
        "settings.c",
        "struct Settings { int retry_count; };\nint read_setting(struct Settings x) { return x.retry_coun; }\n",
        "gcc -fsyntax-only settings.c",
        "gcc",
        "retry_coun;",
        ["retryCount;", "retry_id;", "retry_count;", "retry_limit;"],
        "C",
    ),
    (
        "test_header.py",
        "import unittest\nclass Client(unittest.TestCase):\n def test_header(self): self.assertEqual('text/' + 'csv','application/pdf')\n"
        + "".join(
            f" def test_item_{i}(self): self.assertEqual(1,1)\n" for i in range(9)
        ),
        "python3 -B -m unittest -v test_header",
        "test",
        "application/pdf",
        ["text/html", "text/csv", "text/xml", "text/plain"],
        "B",
    ),
]


def trial(case, arm, root, dry=False):
    name, source, command, mode, bug, options, key = case
    path = root / name
    path.write_text(source)
    argv = command.split()
    env = dict(
        os.environ,
        HOME=str(root),
        HEMOSTAT_DIR=str(root / "logs"),
        XDG_DATA_HOME=str(root / "data"),
        XDG_CONFIG_HOME=str(root / "config"),
        LC_ALL="C",
        NO_COLOR="1",
        RTK_TELEMETRY_DISABLED="1",
    )

    def run(args):
        result = subprocess.run(
            args,
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
        )
        return result.returncode, result.stdout.decode(errors="replace")

    prefix = {
        "raw": [],
        "rtk": [rtk] if mode == "gcc" else [rtk, mode, "--"],
        "hemostat": [hemo, "run" if mode == "gcc" else mode, "--"],
    }[arm]
    question = (
        f"Fix {name} to pass the existing check. Replace the literal {bug!r} using one of these choices: "
        + " ".join(f"{label} {v!r}" for label, v in zip("ABCD", options))
    )
    free = "--literal" in sys.argv
    if free:
        question = f"Fix {name} to make the check pass. What exact text should replace {bug!r}? Keep punctuation that is part of the replacement."
    start = time.monotonic()
    status, log = run(prefix + argv)
    prep = time.monotonic() - start
    if dry:
        print(name, arm, status, len(log), repr(log[:128]))
        for label, v in zip("ABCD", options):
            path.write_text(source.replace(bug, v))
            assert (run(argv)[0] == 0) == (label == key)
        return

    def full():
        return [text(run(argv)[1])]

    result = solve([text(f"$ {command} (exit {status})\n{log}")], question, full, free)
    match = re.match(r"^([A-D])\b", choice(result))
    label = match[1] if match else ""
    if free:
        value = literal(result)
        # Apply only a known literal. Never execute generated source.
        label = "ABCD"[options.index(value)] if value in options else ""
    if label:
        path.write_text(source.replace(bug, options["ABCD".index(label)]))
    passed = run(argv)[0] == 0
    assert passed == (label == key)
    return dict(
        case=name,
        arm=arm,
        key=options["ABCD".index(key)] if free else key,
        literal=free,
        correct=passed,
        status=status,
        evidence=log,
        prep_s=round(prep, 4),
        seconds=round(time.monotonic() - start, 4),
        **result,
    )


rng = random.Random(938)
arms = ["hemostat", "rtk", "raw"]
for i, case in enumerate(cases):
    if i % 3 == 0:
        rng.shuffle(arms)
    for arm in arms[i % 3 :] + arms[: i % 3]:
        with tempfile.TemporaryDirectory() as tmp:
            result = trial(case, arm, Path(tmp), "--dry" in sys.argv)
            if result:
                print(json.dumps(result), flush=True)
