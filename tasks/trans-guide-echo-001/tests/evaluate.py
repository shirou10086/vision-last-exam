import json
import math
import sys
from decimal import Decimal
from pathlib import Path


def reject(_):
    raise ValueError("invalid JSON constant")


def unique(items):
    record = dict(items)
    if len(record) != len(items):
        raise ValueError("duplicate key")
    return record


def grade(answer, truth):
    if type(answer) is not dict or answer.keys() != truth.keys():
        raise ValueError("invalid fields")
    mapping = answer["field_map"]
    if (
        type(mapping) is not list
        or len(mapping) != 12
        or any(type(k) is not int for k in mapping)
        or sorted(mapping) != list(range(12))
    ):
        raise ValueError("invalid permutation")
    roll = answer["roll_micro_px"]
    p = answer["period_days"]
    a = answer["peak_offsets_days"]
    if type(a) is not list or len(a) != 3:
        raise ValueError("invalid offsets")
    if any(
        type(v) not in (int, Decimal) or not math.isfinite(v) for v in [p, *a, roll]
    ):
        raise ValueError("invalid number")
    if not Decimal("1.6") <= p <= Decimal("6.25") or any(abs(v) > p / 2 for v in a):
        raise ValueError("outside allowed range")
    period = truth["period_days"]
    errors = [abs(p - period)] + [
        abs((v - ref).remainder_near(period))
        for v, ref in zip(a, truth["peak_offsets_days"])
    ]
    checks = [
        e <= limit
        for e, limit in zip(errors, [Decimal("0.10")] + [Decimal("0.35")] * 3)
    ]
    roll_error = abs(roll - truth["roll_micro_px"])
    if not math.isfinite(roll_error):
        raise ValueError("invalid error")
    checks.append(roll_error <= 20)
    checks.insert(0, mapping == truth["field_map"])
    return {
        "reward": int(all(checks)),
        "checks": checks,
        "correct_fields": sum(a == b for a, b in zip(mapping, truth["field_map"])),
        "errors_days": list(map(float, errors)),
        "roll_error_micro_px": float(roll_error),
    }


if __name__ == "__main__":
    workspace, logs = map(Path, sys.argv[1:])
    logs.mkdir(parents=True, exist_ok=True)
    gt = json.loads(
        Path(__file__).with_name("gt.json").read_text(), parse_float=Decimal
    )
    try:
        submitted = json.loads(
            (workspace / "answer.json").read_text(encoding="utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
            parse_float=Decimal,
        )
        report = grade(submitted, gt)
    except (OSError, ValueError, ArithmeticError, RecursionError):
        report = {"reward": 0, "error": "Missing or invalid answer"}
    (logs / "report.json").write_text(json.dumps(report, allow_nan=False) + "\n")
    (logs / "reward.txt").write_text(str(report["reward"]) + "\n")
