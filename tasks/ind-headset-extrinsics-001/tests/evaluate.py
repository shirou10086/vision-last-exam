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


def normalized(q):
    biggest = max(map(abs, vector(q, 4)))
    if biggest == 0:
        raise ValueError("zero quaternion")
    scaled = [v / biggest for v in q]
    norm = math.hypot(*scaled)
    return [v / norm for v in scaled]


def grade(answer, truth):
    if type(answer) is not dict or answer.keys() != truth.keys():
        raise ValueError("invalid fields")
    order = answer["order"]
    if (
        type(order) is not list
        or len(order) != 32
        or any(type(i) is not int for i in order)
        or sorted(order) != list(range(32))
    ):
        raise ValueError("invalid order")
    phase = answer["phase"]
    if type(phase) is not int or not 0 <= phase <= 9:
        raise ValueError("invalid phase")
    distance = math.dist(vector(answer["center_mm"], 3), truth["center_mm"])
    q, ref = (normalized(a["quaternion_wxyz"]) for a in (answer, truth))
    chord = min(math.dist(q, ref), math.dist(q, [-x for x in ref]))
    degrees = math.degrees(4 * math.asin(chord / 2))
    if not math.isfinite(distance):
        raise ValueError("invalid distance")
    lens_errors = [
        abs(v - r) for v, r in zip(vector(answer["lens_px"], 6), truth["lens_px"])
    ]
    checks = {
        "lens_px": max(lens_errors) <= 3,
        "order": order == truth["order"],
        "phase": phase == truth["phase"],
        "center_mm": distance <= 5.0,
        "quaternion_wxyz": degrees <= 0.35,
    }
    return {
        "reward": int(all(checks.values())),
        "correct_slots": sum(a == b for a, b in zip(order, truth["order"])),
        "checks": checks,
        "lens_errors_px": lens_errors,
        "distance_mm": distance,
        "rotation_degrees": degrees,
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
