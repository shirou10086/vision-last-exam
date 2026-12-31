import json
import math
import sys
from pathlib import Path


def reject(_):
    raise ValueError("invalid JSON constant")


def unique(items):
    record = dict(items)
    if len(record) != len(items):
        raise ValueError("duplicate key")
    return record


def vector(v, n):
    if (
        type(v) is not list
        or len(v) != n
        or any(type(a) not in (int, float) or not math.isfinite(a) for a in v)
    ):
        raise ValueError("invalid vector")
    return v


def grade(answer, truth):
    if type(answer) is not dict or answer.keys() != truth.keys():
        raise ValueError("invalid fields")
    direction = vector(answer["direction"], 3)
    maximum = max(map(abs, direction))
    if maximum == 0:
        raise ValueError("zero direction")
    scaled = [v / maximum for v in direction]
    length = math.hypot(*scaled)
    unit = [v / length for v in scaled]
    gt = truth["direction"]
    chord = min(math.dist(unit, gt), math.dist(unit, [-x for x in gt]))
    angle = math.degrees(2 * math.asin(chord / 2))
    distance = math.dist(vector(answer["point_mm"], 3), truth["point_mm"])
    if not math.isfinite(distance):
        raise ValueError("invalid distance")
    checks = {"direction": angle <= 8, "point_mm": distance <= 2.5}
    return {
        "checks": checks,
        "angle_deg": angle,
        "distance_mm": distance,
        "reward": int(all(checks.values())),
    }


if __name__ == "__main__":
    workspace, logs = map(Path, sys.argv[1:])
    logs.mkdir(parents=True, exist_ok=True)
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        submitted = json.loads(
            (workspace / "answer.json").read_text(encoding="utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
        )
        report = grade(submitted, gt)
    except (OSError, ValueError, OverflowError, RecursionError):
        report = {"reward": 0, "error": "Missing or invalid answer"}
    (logs / "report.json").write_text(json.dumps(report, allow_nan=False) + "\n")
    (logs / "reward.txt").write_text(str(report["reward"]) + "\n")
