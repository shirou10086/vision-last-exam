"""Grade local predictions and make a private visual report."""

import json
from html import escape
from pathlib import Path


def grade(name, truth, raw):
    failed = [False] * len(truth)
    try:
        answer = json.loads(raw)
    except ValueError:
        return failed
    if type(answer) != list or len(answer) != len(truth):
        return failed
    if name == "visibility":
        return [
            type(x) in (int, float) and 0 <= x <= 100 and abs(x - y) <= 10
            for x, y in zip(answer, truth)
        ]
    if name == "constraints":
        return [
            type(x) == list and all(type(k) == int for k in x) and x == y
            for x, y in zip(answer, truth)
        ]
    if name == "shape":
        return [type(answer[0]) == int and answer == truth]
    raise ValueError(name)


if __name__ == "__main__":
    body = [
        "<meta charset=utf-8><title>HOT3D pilot</title><style>body{max-width:1100px;margin:3em auto;font:18px/1.6 system-ui;color:#18304a}img{max-width:48%;vertical-align:top;margin:5px}h2{border-top:2px solid #299}</style><h1>HOT3D · Astra low</h1>One recording · private author review · click images for full resolution"
    ]
    for name in ["visibility", "constraints", "shape"]:
        d = Path("spatial") / name
        truth = json.loads((d / "truth.json").read_text())
        prediction = json.loads((d / "prediction.json").read_text())
        raw = prediction["answer"]
        result = grade(name, truth, raw)
        print(name, sum(result), len(result), all(result))
        body.append(
            f"<h2>{name} · {sum(result)}/{len(result)}</h2><p>{escape((d / 'prompt.txt').read_text())}</p><b>GT</b> {truth}<br><b>{escape(prediction['model'])}</b> {escape(raw)}<p>Correct by item: {result}</p>"
        )
        for path in sorted(d.glob("*.png")):
            body.append(f'<a href="{path}"><img src="{path}"></a>')
    Path("review.html").write_text("\n".join(body))
