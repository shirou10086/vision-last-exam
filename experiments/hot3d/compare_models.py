"""Local exact scores. Missing responses stay separate from incorrect answers."""

import json
import sys
from html import escape
from pathlib import Path

from compact import GROUPS
from score import grade


def compare(labels):
    tasks = ["viewriskpause", "viewriskrelay", "probe", "timing"]
    body = [
        '<meta charset="utf-8"><title>HOT3D | Compact</title><style>body{max-width:1100px;margin:3em auto;font:17px/1.5 system-ui;color:#19334b}td,th{padding:8px;border-bottom:1px solid #ccc;text-align:left}img{max-width:100%}summary{cursor:pointer}h2{margin-top:3em}</style><h1>HOT3D / compact input</h1><p>Exact decisions. Timing combines both timing samples. Only completed batches are shown. Totals exclude truncated attempts. A dash indicates missing results. Open a group to inspect its prompt and image.</p>'
    ]
    results = {label: {t: [] for t in tasks} for label in labels}
    tokens = dict.fromkeys(labels, 0)
    outputs = dict.fromkeys(labels, 0)
    for name in GROUPS:
        folder = Path("compact") / name
        truth = json.loads((Path("spatial") / name / "truth.json").read_text())
        task = name[:-1] if name[:-1] in tasks else "timing"
        body.append(
            f'<h2>{name}</h2><details><summary>Prompt and input</summary><p>{escape((folder / "prompt.txt").read_text())}</p><img loading="lazy" src="{folder}/1.png"></details><p>GT {truth}</p>'
        )
        for label in labels:
            path = folder / (label + ".json")
            if not path.exists():
                continue
            record = json.loads(path.read_text())
            raw = record["answer"]
            hits = grade(name, truth, raw)
            results[label][task].extend(hits)
            usage = record.get("usage") or {}
            count = usage.get("input_tokens", usage.get("prompt_tokens"))
            outputs[label] += (
                usage.get("output_tokens", usage.get("completion_tokens")) or 0
            )
            if count is not None:
                tokens[label] += count
            body.append(f"<p><b>{escape(label)} {sum(hits)}/5</b> {escape(raw)}</p>")
    rows = []
    for label, groups in results.items():
        data = [f"{sum(v)}/{len(v)}" if v else "—" for v in groups.values()]
        total = [hit for scores in groups.values() for hit in scores]
        print(label, *data, sum(total), len(total), tokens[label], outputs[label])
        rows.append(
            "<tr><td>"
            + "</td><td>".join(
                [
                    escape(label),
                    *data,
                    f"{sum(total)}/{len(total)}",
                    str(tokens[label] or "—"),
                    str(outputs[label] or "—"),
                ]
            )
            + "</td></tr>"
        )
    body.insert(
        1,
        "<table><tr><th>Model</th><th>Single</th><th>Ordered</th><th>Probe</th><th>Timing</th><th>Overall</th><th>Input tokens</th><th>Output tokens</th></tr>"
        + "".join(rows)
        + "</table>",
    )
    Path("comparison.html").write_text("\n".join(body))


if __name__ == "__main__":
    compare(sys.argv[1:])
