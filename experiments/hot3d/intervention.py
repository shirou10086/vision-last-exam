"""Compare stereo and plan views on the same HOT3D counterfactual motions."""

from itertools import combinations, permutations

import cv2
import numpy as np
import shapely as sh
from draft import frame, project_world, save, world


def trajectories(hulls, centers, moves, angles):
    t = np.arange(101)[:, None] / 100
    paths = []
    for h, p, d, r in zip(hulls, centers, moves, angles):
        v = (h - p) @ [1, 1j] * np.exp(1j * t * np.deg2rad(r)) + (
            (p + t * d) @ [1, 1j]
        )[:, None]
        paths.append(sh.polygons(np.stack([v.real, v.imag], axis=2)))
    return paths


def rank(paths):
    # Each pair depends only on the stopping times of its two members.
    pairs = list(combinations(range(5), 2))
    hits = {}

    def count(stops):
        occupied = np.zeros(100, bool)
        for i, j in pairs:
            a, b = stops.get(i, 100), stops.get(j, 100)
            key = i, j, a, b
            if key not in hits:
                ticks = np.arange(1, 101)
                x = paths[i][np.minimum(ticks, a)]
                y = paths[j][np.minimum(ticks, b)]
                hits[key] = sh.area(sh.intersection(x, y)) >= 1e-5
            occupied |= hits[key]
        return int(occupied.sum())

    single = sorted((count({i: 10}), i + 1) for i in range(5))
    double = sorted(
        (count({i: 10, j: 40}), i + 1, j + 1) for i, j in permutations(range(5), 2)
    )
    return single, double


def draw(img, starts, ends, angles):
    out = img.copy()
    for a, b in zip(starts, ends):
        cv2.arrowedLine(
            out, a, b, (0, 75, 255), 3, tipLength=12 / np.linalg.norm(b - a)
        )
    for i, p in enumerate(starts, 1):
        cv2.circle(out, p, 14, (255, 255, 255), -1)
        cv2.putText(out, str(i), p + [-8, 8], 0, 0.72, (0, 0, 0), 2)
    out = cv2.copyMakeBorder(
        out, 0, 55, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)
    )
    for i, r in enumerate(angles):
        cv2.putText(
            out,
            f"{i + 1}: {r:+d} deg",
            (10 + i * out.shape[1] // 5, out.shape[0] - 18),
            0,
            0.72,
            (0, 0, 0),
            2,
        )
    return out


def generate(clip, keys, names, non_greedy=False):
    rng = np.random.default_rng((7381 if non_greedy else 4001) + clip)
    cam, o, ims = frame(clip, 0)
    stereo = ims + frame(clip, 3)[2] + frame(clip, 5)[2]
    hulls = [
        cv2.convexHull(world(o, k)[:, [0, 2]].astype("float32"))[:, 0].astype(float)
        for k in keys
    ]
    centers = np.array([h.mean(0) for h in hulls])

    def plan(x):
        return np.rint(550 + 1300 * (x - centers.mean(0))).astype("int32")

    def eye(x):
        return np.rint(
            project_world(
                cam, np.column_stack([x[:, 0], np.full(len(x), 0.72), x[:, 1]])
            )
        ).astype("int32")

    base = np.full((1100, 1100, 3), 250, np.uint8)
    base[30::65] = base[:, 30::65] = 225
    for h in hulls:
        cv2.fillConvexPoly(base, plan(h), (190, 165, 80))
    boards = []
    photos = []
    one = []
    two = []
    for _ in range(30000):
        moves = rng.uniform(-0.235, 0.235, (5, 2))
        angles = rng.choice([-270, -180, -90, 90, 180, 270], 5)
        dest = centers + moves
        if plan(dest).min() < 25 or plan(dest).max() > 1075:
            continue
        if any(np.linalg.norm(a - b) < 38 for a in eye(dest) for b in eye(centers)):
            continue
        if any(np.linalg.norm(a - b) < 32 for a, b in combinations(eye(dest), 2)):
            continue
        paths = trajectories(hulls, centers, moves, angles)
        single, double = rank(paths)
        a, i = single[0]
        b, j, k = double[0]
        if single[1][0] - a < 10 or double[1][0] - b < 8 or a - b < 10:
            continue
        if (
            ((non_greedy or len(one) % 2 == 1) and i == j)
            or (not non_greedy and one.count(i) >= 2)
            or [j, k] in two
        ):
            continue
        # Reject interventions sensitive to plan-view pixel quantization.
        rounded = trajectories(
            [plan(h) / 1300 for h in hulls],
            plan(centers) / 1300,
            (plan(dest) - plan(centers)) / 1300,
            angles,
        )
        s, d = rank(rounded)
        if (
            s[0][1] != i
            or d[0][1:] != (j, k)
            or s[1][0] == s[0][0]
            or d[1][0] == d[0][0]
        ):
            continue
        one.append(i)
        two.append([j, k])
        boards.append(draw(base, plan(centers), plan(dest), angles))
        photos.append(draw(ims[0], eye(centers), eye(dest), angles))
        print(clip, _, single[0], double[0], flush=True)
        if len(one) == 5:
            break
    if len(one) != 5:
        raise ValueError("insufficient separated cases")
    motion = """Each of the five scenarios starts from the original layout. Model only the five numbered objects by convex top-down footprints. They translate at constant speed from white dot center to arrow tip in 100 ticks while turning uniformly about the moving dot by the signed angle below the image (positive clockwise viewed from above, use entire turn). They pass through each other. Stopping means cancel all remaining translation and rotation after the specified tick, leaving an obstacle. Minimize the number of integer ticks 1..100 with ANY pair overlapping by at least 10 square millimeters. Count simultaneous overlaps once. """
    single_prompt = "Stop one object at tick 10. Return only a JSON array of five winning integer IDs, one per scenario."
    plan_prompt = "Five metric plans, grid 5 cm. "
    ego_prompt = f"First six images are left/right pairs at frames 0,3,5. Last five are motion commands projected onto the tabletop in frame 0 left. Use frame 0 for geometry. IDs 1 to 5 in order are {names}. Ignore hands and other objects. "
    order_prompt = "Stop one object at tick 10 and a different one at tick 40. Search all 20 ordered pairs. Return only five [firstID,secondID] pairs in a JSON array."
    if non_greedy:
        save(
            f"lookahead{clip}", ego_prompt + motion + order_prompt, stereo + photos, two
        )
        save(f"control{clip}", plan_prompt + motion + order_prompt, boards, two)
        return
    save(f"ego{clip}", ego_prompt + motion + single_prompt, stereo + photos, one)
    save(f"plan{clip}", plan_prompt + motion + single_prompt, boards, one)
    save(f"order{clip}", plan_prompt + motion + order_prompt, boards, two)
    save(f"sequence{clip}", ego_prompt + motion + order_prompt, stereo + photos, two)


if __name__ == "__main__":
    for clip, keys, names in [
        (0, [4, 13, 15, 33, 23], "wooden spoon, mustard, ranch, remote, glasses"),
        (6, [28, 30, 31, 7, 9], "keyboard, puzzle cube, mouse, coffee pot, white mug"),
    ]:
        generate(clip, keys, names)
        generate(clip, keys, names, True)
