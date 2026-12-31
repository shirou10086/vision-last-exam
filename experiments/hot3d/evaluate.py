import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

from score import CHALLENGES, DECISIONS, PAUSES

model = os.environ["MODEL"]
for i in sys.argv[1:]:
    if (
        i not in PAUSES
        and i not in DECISIONS
        and i not in CHALLENGES
        and i not in ("shape", "constraints", "visibility")
    ):
        raise ValueError(i)
    path = Path("spatial") / i
    question = (path / "prompt.txt").read_text()
    content = [{"type": "input_text", "text": question}]
    for j in range(1, 1 + len(list(path.glob("*.png")))):
        content.append(
            {
                "type": "input_image",
                "detail": "high",
                "image_url": "data:image/png;base64,"
                + base64.b64encode((path / f"{j}.png").read_bytes()).decode(),
            }
        )
    req = {
        "model": model,
        "store": False,
        "stream": True,
        "instructions": "Answer the visual measurement question without tools.",
        "reasoning": {"effort": "low"},
        "input": [{"role": "user", "content": content}],
    }
    token = os.environ["API_KEY"]
    r = urllib.request.Request(
        os.environ["RESPONSES_URL"],
        data=json.dumps(req).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token,
        },
    )
    try:
        with urllib.request.urlopen(r, timeout=240) as ans:
            for line in ans:
                if not line.startswith(b"data: {"):
                    continue
                evt = json.loads(line[6:])
                if evt["type"] == "response.completed":
                    res = evt["response"]
                    out = "".join(
                        c["text"]
                        for o in res["output"]
                        if o["type"] == "message"
                        for c in o["content"]
                        if c["type"] == "output_text"
                    )
                    print(i, res["model"], out, flush=True)
                    (path / "prediction.json").write_text(
                        json.dumps(
                            {
                                "model": res["model"],
                                "usage": res["usage"],
                                "answer": out,
                            },
                            indent=2,
                        )
                    )
                    break
                if evt["type"] in ("error", "response.failed"):
                    raise RuntimeError(evt["type"])
            else:
                raise RuntimeError("no completion")
    except urllib.error.HTTPError as e:
        raise SystemExit(e.code) from e
