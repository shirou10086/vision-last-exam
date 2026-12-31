"""Finite pauses on two-leg trajectories. All trials use fixed seeds."""

from itertools import combinations, permutations

import cv2
import numpy as np
import shapely as sh
from draft import frame, project_world, save, world
from intervention import draw, trajectories


def paused(t, at):
    return t - np.clip(t - at, 0, 30)


def options(paths):
    ticks = np.arange(1, 101)
    hits = {}

    def cost(stops):
        busy = np.zeros(100, bool)
        for i, j in combinations(range(5), 2):
            a, b = stops.get(i, 100), stops.get(j, 100)
            if (i, j, a, b) not in hits:
                x, y = paths[i][paused(ticks, a)], paths[j][paused(ticks, b)]
                hits[i, j, a, b] = sh.area(sh.intersection(x, y)) >= 1e-5
            busy |= hits[i, j, a, b]
        return int(busy.sum())

    single = sorted((cost({i: 10}), i + 1) for i in range(5))
    timed = sorted((cost({i: t}), i + 1, t) for i in range(5) for t in [10, 30, 50, 70])
    pair = sorted(
        (cost({i: 10, j: 40}), i + 1, j + 1) for i, j in permutations(range(5), 2)
    )
    return single, timed, pair


def bent(hulls, centers, mid, end, angles):
    paths = trajectories(hulls, centers, end - centers, angles)
    offset = mid - (centers + end) / 2
    weight = 1 - abs(np.arange(101) - 50) / 50
    for path, v in zip(paths, offset):
        points = sh.get_coordinates(path).reshape(101, -1, 2)
        path[:] = sh.polygons(points + weight[:, None, None] * v)
    return paths


def render(img, a, b, c, angles):
    out = img.copy()
    for x, y in zip(b, c):
        cv2.arrowedLine(
            out, x, y, (210, 90, 0), 3, tipLength=12 / np.linalg.norm(x - y)
        )
    out = draw(out, a, b, angles)
    for i, p in enumerate(b, 1):
        cv2.circle(out, p, 11, (0, 230, 255), -1)
        cv2.putText(out, str(i), p + [-6, 6], 0, 0.55, (0, 0, 0), 2)
    return out


def scenarios(hulls, centers, mid, end, angles, robust):
    normal = options(bent(hulls, centers, mid, end, angles))
    if not robust:
        return normal, normal
    reverse = options(bent(hulls, centers, mid, end, -angles))
    fixed = options(bent(hulls, centers, mid, end, angles * 0))
    worst = []
    for groups in zip(normal, reverse, fixed):
        costs = {}
        for group in groups:
            for cost, *action in group:
                key = tuple(action)
                costs[key] = max(cost, costs.get(key, 0))
        worst.append(sorted((cost, *key) for key, cost in costs.items()))
    return worst, normal


def generate(c, keys, names, variant):
    retime = variant == "retime"
    robust = variant != "standard"
    cam, o, ims = frame(c, 0)
    rng = np.random.default_rng(
        {"retime": 35087, "risk": 17205, "standard": 8754}[variant] + c
    )
    hulls = [
        cv2.convexHull(world(o, k)[:, [0, 2]].astype("float32"))[:, 0].astype(float)
        for k in keys
    ]
    centers = np.array([h.mean(0) for h in hulls])

    def plan(p):
        return np.rint((p - centers.mean(0)) * 1300 + 550).astype("int32")

    def eye(p):
        return np.rint(
            project_world(cam, np.column_stack([p[:, 0], np.full(5, 0.72), p[:, 1]]))
        ).astype("int32")

    base = np.full((1100, 1100, 3), 250, np.uint8)
    base[30::65] = base[:, 30::65] = 225
    for h in hulls:
        cv2.fillConvexPoly(base, plan(h), (190, 165, 80))
    batches = {name: ([], [], []) for name in ["pause", "timing", "relay"]}
    for trial in range(90000):
        mid = centers + rng.uniform(-0.18, 0.18, (5, 2))
        end = mid + rng.uniform(-0.18, 0.18, (5, 2))
        angles = rng.choice([-360, -270, -180, 180, 270, 360], 5)
        xy = plan(np.vstack([mid, end]))
        if xy.min() < 25 or xy.max() > 1075:
            continue
        points = np.vstack([eye(centers), eye(mid), eye(end)])
        if min(np.linalg.norm(a - b) for a, b in combinations(points, 2)) < 31:
            continue
        if np.min(np.linalg.norm(eye(mid) - eye(end), axis=1)) < 43:
            continue
        ranks, normal = scenarios(hulls, centers, mid, end, angles, robust)
        for idx, (name, (boards, photos, answers)) in enumerate(batches.items()):
            best, second = ranks[idx][:2]
            if retime and (
                idx != 1
                or any(
                    row[2] == best[2]
                    for row in normal[idx]
                    if row[0] == normal[idx][0][0]
                )
            ):
                continue
            if len(answers) == 5 or second[0] - best[0] < [10, 7, 8][idx]:
                continue
            if robust and best[1:] == normal[idx][0][1:]:
                continue
            answer = best[1] if idx == 0 else list(best[1:])
            if answers.count(answer) >= (2 if idx == 0 else 1):
                continue
            if idx == 1 and sum(x[1] == best[2] for x in answers) >= 2:
                continue
            if not robust and idx == 2 and best[1] == ranks[0][0][1]:
                continue
            rounded = scenarios(
                [plan(h) / 1300 for h in hulls],
                plan(centers) / 1300,
                plan(mid) / 1300,
                plan(end) / 1300,
                angles,
                robust,
            )[0][idx]
            if rounded[0][1:] != best[1:] or rounded[1][0] == rounded[0][0]:
                continue
            boards.append(render(base, plan(centers), plan(mid), plan(end), angles))
            photos.append(render(ims[0], eye(centers), eye(mid), eye(end), angles))
            answers.append(answer)
            print(c, trial, name, best, flush=True)
        if len(batches["timing"][2]) == 5 and (
            retime or all(len(batch[2]) == 5 for batch in batches.values())
        ):
            break
    else:
        raise ValueError("not enough well-separated examples")
    common = """Five independent scenarios. Use only numbered convex top-down footprints. Each local motion clock runs from 0 to 100. Its pivot travels linearly from white center to matching numbered yellow center (red segment, local ticks 0-50), then linearly to blue arrow tip (50-100). The polygon simultaneously turns uniformly around its moving pivot through the full signed angle printed below (positive clockwise from above). Pausing after global tick T freezes BOTH position and rotation for 30 ticks. Then resume at normal speed from that pose with no catch-up. Polygons pass through each other. Minimize the number of global integer ticks 1..100 where any pair overlaps by at least 10 square millimeters. Count simultaneous overlaps once. """
    if robust:
        common += "There are three possible worlds: all angles as shown, all angles negated, or all angles zero. Translations are identical. Pick the same action before learning the world. For each action compute the overlap tick count separately in each world and minimize the MAXIMUM of the three counts. "
    tasks = [
        "Pause one object after tick 10. Return five integer IDs in a JSON array.",
        "Pause one object after tick 10, 30, 50 or 70. Return five [ID,tick] pairs in a JSON array.",
        "Pause one object after tick 10, then a different one after tick 40. Return five [firstID,secondID] pairs in a JSON array.",
    ]
    stereo = ims + frame(c, 3)[2] + frame(c, 5)[2]
    for (name, (boards, photos, answers)), task in zip(batches.items(), tasks):
        if retime:
            if name != "timing":
                continue
            name = "retime"
        elif robust:
            name = "risk" + name
        save(
            name + str(c), "Metric plans, 5 cm grid. " + common + task, boards, answers
        )
        save(
            "view" + name + str(c),
            f"First six images: stereo pairs at frames 0,3,5. Next five: motion commands projected on the table at frame 0. IDs 1..5 are {names}. Ignore hands. "
            + common
            + task,
            stereo + photos,
            answers,
        )


if __name__ == "__main__":
    for c, keys, names in [
        (0, [4, 13, 15, 33, 23], "spoon, mustard, ranch, remote, glasses"),
        (6, [28, 30, 31, 7, 9], "keyboard, puzzle cube, mouse, coffee pot, mug"),
    ]:
        for variant in ("standard", "risk", "retime"):
            generate(c, keys, names, variant)
