"""Grade local predictions and make a private visual report."""

import json
from html import escape
from pathlib import Path

CHALLENGES = [
    f"{kind}{clip}"
    for kind in ("impact", "spin", "freeze", "brake", "exposure", "reveal", "peak")
    for clip in (0, 6)
] + ["freeze0b", "freeze6b"]


DECISIONS = [
    f"{name}{clip}"
    for name in ("plan", "ego", "order", "sequence", "control", "lookahead", "probe")
    for clip in (0, 6)
]


PAUSES = [
    f"{view}{risk}{mode}{clip}"
    for risk in ("", "risk")
    for mode in ("pause", "timing", "relay")
    for view in ("", "view")
    for clip in (0, 6)
] + ["retime0", "retime6", "viewretime0", "viewretime6"]


def close(x, y):
    return type(x) in (int, float) and 0 <= x <= 100 and abs(x - y) <= 10


def grade(name, truth, raw):
    failed = [False] * len(truth)
    try:
        answer = json.loads(raw)
    except ValueError:
        return failed
    if type(answer) != list or len(answer) != len(truth):
        return failed
    if name in DECISIONS or name in PAUSES:
        if name.startswith(("plan", "ego")) or name[:-1].endswith("pause"):
            return [type(x) == int and x == y for x, y in zip(answer, truth)]
        return [
            type(x) == list and all(type(i) == int for i in x) and x == y
            for x, y in zip(answer, truth)
        ]
    if name in CHALLENGES and name.startswith(
        ("impact", "spin", "freeze", "brake", "exposure")
    ):
        return [
            type(x) == list
            and len(x) == len(y)
            and all(type(i) == int for i in x[:-1])
            and x[:-1] == y[:-1]
            and close(x[-1], y[-1])
            for x, y in zip(answer, truth)
        ]
    if name == "visibility" or name in CHALLENGES:
        return [close(x, y) for x, y in zip(answer, truth)]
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
        "<meta charset=utf-8><title>HOT3D pilot</title><style>body{max-width:1100px;margin:3em auto;font:18px/1.6 system-ui;color:#18304a}img{max-width:48%;vertical-align:top;margin:5px}h2{border-top:2px solid #299}</style><h1>HOT3D · Astra low</h1>Exploratory pilot · private author review · click images for full resolution"
    ]
    import sys

    mode = sys.argv[1] if len(sys.argv) > 1 else "review"
    groups = {
        "review": ["visibility", "constraints", "shape"],
        "challenge": CHALLENGES,
        "decisions": DECISIONS,
        "pauses": PAUSES,
    }
    summary = {}
    for name in groups[mode]:
        d = Path("spatial") / name
        truth = json.loads((d / "truth.json").read_text())
        prediction = json.loads((d / "prediction.json").read_text())
        raw = prediction["answer"]
        result = grade(name, truth, raw)
        summary.setdefault(name[:-1], []).extend(result)
        print(name, sum(result), len(result), all(result))
        body.append(
            f"<h2 id='{name}'>{name} · {sum(result)}/{len(result)}</h2><p>{escape((d / 'prompt.txt').read_text())}</p><b>GT</b> {truth}<br><b>{escape(prediction['model'])}</b> {escape(raw)}<p>Correct by item: {result}</p>"
        )
        for path in sorted(d.glob("*.png"), key=lambda p: int(p.stem)):
            body.append(f'<a href="{path}"><img loading="lazy" src="{path}"></a>')
    if mode == "pauses":
        rows = []
        for task in [
            "pause",
            "timing",
            "relay",
            "riskpause",
            "risktiming",
            "retime",
            "riskrelay",
        ]:
            cells = []
            for key in [task, "view" + task]:
                scores = summary[key]
                cells.append(
                    f'<td><a href="#{key}0">{sum(scores)}/{len(scores)}</a></td>'
                )
            rows.append(f"<tr><td>{task}</td>{''.join(cells)}</tr>")
        body.insert(
            1,
            '<p>Exact action match. Each cell covers two batches of five decisions. Click a score to inspect the inputs.</p><table cellpadding="8"><tr><th>Task</th><th>Plan</th><th>Stereo</th></tr>'
            + "".join(rows)
            + "</table>",
        )
    Path(f"{mode}.html").write_text("\n".join(body))
