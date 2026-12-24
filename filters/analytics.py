"""Local reports over explicitly supplied exports. Do not read ambient history."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
import json
import re
import subprocess
from pathlib import Path

EXE = Path(__file__).resolve().parents[1] / "hemostat"


def corrections(source, minimum=2):
    """Count repeated changes in option names after a failed tool invocation."""
    pending = {}
    previous = {}
    pairs = Counter()
    for line in source.splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        session = item.get("sessionId", "")
        message = item.get("message", {})
        if not isinstance(message, dict):
            continue
        blocks = message.get("content", [])
        if not isinstance(blocks, list):
            continue
        for b in blocks:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and b.get("name") in ("Bash", "RunCommand"):
                cmd = b.get("input", {}).get("command", "")
                if not isinstance(cmd, str) or not re.fullmatch(
                    r"[a-zA-Z0-9_./=:+@ ,%-]+", cmd
                ):
                    continue
                words = cmd.split()
                if words[:1] == ["hemostat"]:
                    words = words[1:]
                    if words[:1] == ["run"]:
                        words = words[1:]
                    if words[:1] == ["--"]:
                        words = words[1:]
                if not words or not b.get("id"):
                    continue
                # Retain only a basename and option names, never option values.
                exe = Path(words[0]).name
                flags = tuple(
                    sorted(
                        set(
                            w.split("=")[0]
                            for w in words[1:]
                            if re.match(r"^--?[A-Za-z]", w)
                        )
                    )
                )
                pending[(session, b["id"])] = (exe, flags)
            if b.get("type") != "tool_result":
                continue
            call = pending.pop((session, b.get("tool_use_id")), None)
            if not call:
                continue
            exe, flags = call
            old = previous.pop(session, None)
            if b.get("is_error") is True:
                previous[session] = call
            elif (
                old
                and old[0] == exe
                and old[1] != flags
                and b.get("is_error", False) is False
            ):
                pairs[(exe, old[1], flags)] += 1
    return [
        dict(program=p, before=old, after=new, count=n)
        for (p, old, new), n in pairs.most_common()
        if n >= minimum
    ]


def economics(data, period, rate):
    """Group ccusage spending alongside estimates from Hemostat's own journal."""
    if rate is not None and (not rate.is_finite() or rate < 0):
        raise ValueError("price must be finite and nonnegative")
    ledger = json.loads(
        subprocess.check_output([EXE, "gain", "--json", "--" + period])
    )["periods"]
    costs = defaultdict(Decimal)
    for row in data["daily"]:
        day = date.fromisoformat(row["date"])
        if period == "weekly":
            day -= timedelta(days=day.weekday())
        bucket = day.isoformat()[:7] if period == "monthly" else day.isoformat()
        cost = Decimal(str(row["totalCost"]))
        if not cost.is_finite() or cost < 0:
            raise ValueError("invalid cost")
        costs[bucket] += cost
    out = []
    for key in sorted(ledger.keys() | costs.keys()):
        saved = ledger.get(key, {}).get("net_saved_tokens")
        out.append(
            dict(
                period=key,
                reported_usd=str(costs[key]) if key in costs else None,
                estimated_net_tokens=saved,
                hypothetical_usd=str(saved * rate / 1_000_000)
                if saved is not None and rate is not None
                else None,
            )
        )
    return out
