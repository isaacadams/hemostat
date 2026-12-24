import re, json, base64, urllib.request


def text(s):
    return dict(type="text", text=s)


def picture(data):
    return dict(
        type="image_url",
        image_url=dict(url="data:image/png;base64," + base64.b64encode(data).decode()),
    )


def ask(messages):
    req = urllib.request.Request(
        "http://127.0.0.1:18755/v1/chat/completions",
        data=json.dumps(
            dict(
                messages=messages,
                seed=451,
                temperature=0,
                max_tokens=32,
                cache_prompt=False,
            )
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as response:
        out = json.load(response)
    usage = out["usage"]
    assert usage["prompt_tokens_details"]["cached_tokens"] == 0
    return dict(
        answer=out["choices"][0]["message"]["content"].strip(),
        input=usage["prompt_tokens"],
        output=usage["completion_tokens"],
        total=usage["total_tokens"],
        model=out["model"],
        server=out["system_fingerprint"],
    )


def solve(parts, question, full, literal=False):
    instruction = (
        " Return only the replacement literal without quotes or explanation."
        if literal
        else " Answer only A, B, C, or D."
    )
    prompt = (
        question
        + instruction
        + " If the evidence is insufficient, answer MORE to get the full output once."
    )
    messages = [dict(role="user", content=parts + [text(prompt)])]
    turns = [ask(messages)]
    if turns[0]["answer"].upper().strip(" .") == "MORE":
        messages += [
            dict(role="assistant", content=turns[0]["answer"]),
            dict(
                role="user",
                content=full() + [text(question + instruction)],
            ),
        ]
        turns.append(ask(messages))
    return dict(
        turns=turns,
        **{k: sum(t[k] for t in turns) for k in ("input", "output", "total")},
    )


def choice(result):
    # Reject echoed answer lists even if the first letter happens to be right.
    if len(set(re.findall(r"\b[A-D]\b", result["turns"][-1]["answer"]))) > 1:
        return ""
    match = re.match(r"^([A-D])\b", result["turns"][-1]["answer"].strip(" .()").upper())
    return match[1] if match else ""


def literal(result):
    return result["turns"][-1]["answer"].strip().strip(chr(96) + chr(39) + chr(34))
