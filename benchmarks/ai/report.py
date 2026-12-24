"""Audit scoring and aggregate measured tokens, elapsed seconds and scenario cost."""

import argparse
import json
from pathlib import Path
from model import choice, literal


def summarize(path, hourly):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    arms = {r["arm"] for r in rows}
    cases = {str(r["case"]) for r in rows}
    assert (
        len(cases) == 6
        and len(arms) == 3
        and len({(r["arm"], str(r["case"])) for r in rows}) == len(rows) == 18
    )
    for r in rows:
        assert (
            r["total"]
            == r["input"] + r["output"]
            == sum(t["total"] for t in r["turns"])
        )
        assert r["correct"] == (
            (literal(r) if r.get("literal") else choice(r)) == r["key"]
        )
    print(
        "| Input | Passed | Follow-ups | Input tokens | Output tokens | Total tokens | Total seconds | Est. USD |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    names = {
        "raw": "Unfiltered",
        "rtk": "RTK",
        "hemostat": "Hemostat",
        "pframes": "pframes",
        "platelet": "Platelet",
    }
    for arm in sorted(arms):
        group = [r for r in rows if r["arm"] == arm]

        def total(k):
            return sum(r[k] for r in group)

        followups = sum(len(r["turns"]) - 1 for r in group)
        secs = total("seconds")
        print(
            f"| {names[arm]} | {total('correct')}/6 | {followups} | {total('input'):,} | {total('output'):,} | {total('total'):,} | {secs:.2f} | {hourly * secs / 3600:.5f} |"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    parser.add_argument("--hourly", default=0.20, type=float)
    args = parser.parse_args()
    summarize(args.results, args.hourly)
