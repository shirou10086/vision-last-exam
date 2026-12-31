"""Generate independent harder batches for two HOT3D recordings."""

import itertools

import cv2
import numpy as np
from draft import frame, mask, save, world


def contact(a, b, d):
    # Continuous SAT on the two moving convex polygons in relative coordinates.
    lo, hi = 0.0, 1.0
    for h in (a, b):
        axes = (h - np.roll(h, 1, axis=0))[:, ::-1] * [1, -1]
        axes /= np.linalg.norm(axes, axis=1)[:, None]
        x, y = a @ axes.T, b @ axes.T
        v = axes @ d
        left = y.min(0) - x.max(0)
        right = y.max(0) - x.min(0)
        still = abs(v) < 1e-12
        if np.any(still & ((left > 0) | (right < 0))):
            return None
        if still.all():
            continue
        t = np.array([left[~still], right[~still]]) / v[~still]
        lo = max(lo, t.min(0).max())
        hi = min(hi, t.max(0).min())
    return float(lo) if lo <= hi else None


def spin_events(hull, centers, steps, angles, pairs, exposure=False, stop=None):
    # Use millimeters. OpenCV can miss small intersections on meter-scale meshes.
    times = np.arange(1, 101) / 100
    paths = []
    for h, a, d, angle in zip(hull, centers, steps, angles):
        r = np.deg2rad(times * angle)
        co, si = np.cos(r), np.sin(r)
        matrices = np.stack([co, si, -si, co], axis=1).reshape(-1, 2, 2)
        paths.append(
            (1000 * ((h - a) @ matrices + a + times[:, None, None] * d)).astype(
                "float32"
            )
        )
    if stop is not None:
        n, tick = stop
        paths[n][tick:] = paths[n][tick - 1]
    events = []
    occupied = set()
    for i, j in pairs:
        for tick, (a, b) in enumerate(zip(paths[i], paths[j]), 1):
            if cv2.intersectConvexConvex(a, b)[0] >= 10:
                if exposure:
                    occupied.add(tick)
                    continue
                events.append((tick / 100, i + 1, j + 1))
                break
    return len(occupied) if exposure else sorted(events)


def collision(c, keys, o, photo, rng, mode="impact"):
    spin = mode != "impact"
    freeze = mode in ("freeze", "exposure", "brake")
    exposure = mode in ("exposure", "brake")
    hull = [
        cv2.convexHull(world(o, k)[:, [0, 2]].astype("float32"))[:, 0, :].astype(float)
        for k in keys
    ]
    centers = np.array([h.mean(0) for h in hull])
    origin = centers.mean(0)

    def pixel(x):
        return np.rint((x - origin) * 1300 + 550).astype("int32")

    pairs = list(itertools.combinations(range(len(keys)), 2))
    if any(contact(hull[i], hull[j], np.zeros(2)) is not None for i, j in pairs):
        raise ValueError("initial overlap")
    images = [photo]
    truth = []
    for k in range(5) if freeze else rng.permutation(5):
        for _ in range(5000):
            steps = rng.uniform(-0.24, 0.24, centers.shape)
            ends = pixel(centers + steps)
            if (
                ends.min() < 35
                or ends.max() > 1065
                or min(np.linalg.norm(steps, axis=1)) < 0.05
            ):
                continue
            events = sorted(
                (t, i + 1, j + 1)
                for i, j in pairs
                if (t := contact(hull[i], hull[j], steps[i] - steps[j])) is not None
            )
            if spin:
                angles = rng.choice([-270, -180, -90, 90, 180, 270], len(keys))
                linear = events
                events = spin_events(hull, centers, steps, angles, pairs)
                if events and linear and events[0][1:] == linear[0][1:]:
                    continue
            if (
                len(events) >= 2
                and (freeze or 0.12 + 0.12 * k < events[0][0] < 0.24 + 0.12 * k)
                and events[1][0] - events[0][0] > 0.09
            ):
                if freeze:
                    outcomes = []
                    for n in range(len(keys)):
                        if mode == "brake":
                            for tick in (5, 25, 45, 65, 85):
                                ticks = spin_events(
                                    hull, centers, steps, angles, pairs, True, (n, tick)
                                )
                                outcomes.append((1 - ticks / 100, n + 1, tick))
                            continue
                        moves = steps.copy()
                        turns = angles.copy()
                        moves[n] = 0
                        turns[n] = 0
                        if exposure:
                            ticks = spin_events(
                                hull, centers, moves, turns, pairs, True
                            )
                            outcomes.append((1 - ticks / 100, n + 1))
                            continue
                        hits = spin_events(hull, centers, moves, turns, pairs)
                        outcomes.append((hits[0][0] if hits else 1.0, n + 1))
                    outcomes.sort(reverse=True)
                    if exposure and (
                        outcomes[0][0] > 0.9
                        or sum(x[0] == outcomes[0][1] for x in truth) >= 2
                    ):
                        continue
                    if str(c).endswith("b") and (
                        sum(answer[0] == outcomes[0][1] for answer in truth) >= 2
                        or outcomes[0][0] >= 0.95
                    ):
                        continue
                    if outcomes[0][0] - outcomes[1][0] < 0.15:
                        continue
                break
        else:
            raise ValueError("no separated event")
        t, i, j = events[0]
        truth.append(
            [
                *outcomes[0][1:],
                round((1 - outcomes[0][0] if exposure else outcomes[0][0]) * 100),
            ]
            if freeze
            else [i, j, round(t * 100, 3)]
        )
        im = np.full((1100, 1100, 3), 250, np.uint8)
        for a in range(30, 1100, 65):
            for line in [im[:, a], im[a]]:
                line[:] = 226
        for h in hull:
            cv2.fillConvexPoly(im, pixel(h), (223, 213, 180))
            cv2.polylines(im, [pixel(h)], True, (70, 65, 30), 2)
        for a, b in zip(pixel(centers), ends):
            cv2.arrowedLine(
                im, a, b, (15, 70, 220), 3, tipLength=15 / np.linalg.norm(a - b)
            )
        for idx, a in enumerate(pixel(centers), 1):
            cv2.circle(im, a, 15, (255, 255, 255), -1)
            cv2.putText(im, str(idx), a + [-9, 9], 0, 0.8, (0, 0, 0), 2)
        if spin:
            im = cv2.copyMakeBorder(
                im, 0, 65, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)
            )
            for n, angle in enumerate(angles, 1):
                cv2.putText(
                    im,
                    f"{n}: {angle:+d} deg",
                    ((n - 1) * 220 + 8, 1140),
                    0,
                    0.75,
                    (10, 10, 10),
                    2,
                )
        images.append(im)
    prompt = """First photo is context. In each of the five independent metric top views all blue convex footprints start simultaneously. Each translates at constant velocity from the center of its numbered white dot to the corresponding red arrow tip over 100 time units. No rotation. Grid spacing 5 cm. Only polygons count, ignore annotations. Identify the FIRST pair whose boundaries touch and the time of contact. Return five JSON triples in one array [[lowerID,higherID,time],...]. Pair must be exact and time within 10 units."""
    if spin:
        prompt = prompt.replace(
            "No rotation.",
            "At the same time each polygon rotates uniformly around its own moving dot through the signed angle printed below the board (positive clockwise on screen, negative counterclockwise, use the entire specified turn).",
        ).replace(
            "whose boundaries touch",
            "whose overlap area reaches at least 10 square millimeters at an integer tick (check ticks 1 through 100 only)",
        )
    if freeze:
        prompt = (
            prompt.split("Identify")[0]
            + """Before motion, choose exactly ONE polygon to keep stationary (cancel both its translation and rotation, it remains an obstacle). Maximize the first integer tick at which ANY two polygons overlap by at least 10 square millimeters. Check ticks 1 to 100, record 100 if none. Return a JSON array of five [frozenID, bestTick] pairs. ID exact, tick within 10."""
        )
    if exposure:
        prompt = (
            prompt.split("Maximize")[0]
            + """The polygons pass through each other without changing trajectories. Count how many integer ticks from 1 through 100 have at least one pair overlapping by 10 square millimeters or more. Count each tick only once even for multiple simultaneous overlaps. Minimize this count by choosing the stationary polygon. Return a JSON array of five [frozenID, minimumCount] pairs. ID exact and count within 10."""
        )
    if mode == "brake":
        prompt = (
            prompt.split("Before motion")[0]
            + """Choose exactly one polygon and one stop tick from 5, 25, 45, 65, 85. It follows its motion through that tick and stays at that position and orientation thereafter. All others continue unchanged. The polygons pass through each other. Count integer ticks 1 through 100 when at least one pair overlaps by 10 square millimeters or more, counting each tick only once. Minimize this count over all 25 choices. Return a JSON array of five [polygonID, stopTick, minimumCount] triples. ID and stopTick exact, count within 10."""
        )
    save(
        mode + str(c),
        prompt,
        images,
        truth,
    )


def reveal(c, keys, o, photo, dynamic=False):
    rng = np.random.default_rng(112 + c)
    layers = []
    for k in keys:
        m = mask(o[k])
        y, x = np.where(m)
        crop = m[y.min() : y.max() + 1, x.min() : x.max() + 1]
        h, w = crop.shape
        if max(h, w) > 150:
            continue
        layer = np.zeros((201, 201), bool)
        a, b = 100 - h // 2, 100 - w // 2
        layer[a : a + h, b : b + w] = crop
        layers.append(layer)
    images = [photo]
    truth = []
    for band in rng.permutation(5):
        for _ in range(5000):
            a, b, d = [
                np.roll(layers[i], rng.integers(-15, 16, 2), axis=(0, 1))
                for i in rng.choice(len(layers), 3, replace=False)
            ]
            if dynamic:
                # Each blocker traverses the panel through its displayed midpoint.
                directions = np.array([[1, 0], [0, 1], [-1, 1], [1, 1]])
                v, w = directions[rng.choice(4, 2, replace=False)] * rng.choice(
                    [-1, 1], (2, 1)
                )
                y, x = np.where(a)
                curve = []
                for t in range(-50, 51):
                    by, bx = y - t * v[1], x - t * v[0]
                    dy, dx = y - t * w[1], x - t * w[0]

                    def sample(layer, row, col):
                        return (
                            layer[row % 201, col % 201]
                            & (row >= 0)
                            & (col >= 0)
                            & (row < 201)
                            & (col < 201)
                        )

                    curve.append(100 * np.mean(sample(b, by, bx) & ~sample(d, dy, dx)))
                tick = int(np.argmax(curve))
                if (
                    tick // 20 == band
                    and max(curve) > 25
                    and max(curve)
                    - max(z for j, z in enumerate(curve) if abs(j - tick) > 10)
                    > 6
                ):
                    break
                continue
            remaining = np.rot90(d, -1)
            gain = 100 * (a & b & ~remaining).sum() / a.sum()
            if (
                4 + 14 * band < gain < 17 + 14 * band
                and (a & b & remaining).sum() > 0.10 * a.sum()
            ):
                break
        else:
            raise ValueError("no layered example")
        truth.append(tick if dynamic else round(float(gain), 3))
        panels = []
        for layer, color in zip(
            [a, b, d], [(190, 90, 30), (40, 70, 200), (60, 145, 30)]
        ):
            panel = np.full((201, 201, 3), 250, np.uint8)
            panel[::20] = 215
            panel[:, ::20] = 215
            panel[layer] = color
            panels.append(
                cv2.resize(panel, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
            )
        if dynamic:
            for panel, velocity in zip(panels[1:], [v, w]):
                cv2.arrowedLine(
                    panel,
                    tuple(301 - 150 * velocity),
                    tuple(301 + 150 * velocity),
                    (10, 10, 10),
                    3,
                    tipLength=0.08,
                )
        images.append(np.hstack(panels))
    if dynamic:
        save(
            f"peak{c}",
            """Photo for context. Each next image shows three aligned 201x201 panels magnified 3x. Superimpose the panels by matching centers. Blue target is fixed, red and green are opaque blockers. All shapes are shown at tick 50. Each blocker translates uniformly according to its black arrow from tick 0 (panel center moved to tail) to tick 100 (center moved to tip). Each nonzero axis moves exactly one original pixel per tick. Ignore grid and arrow ink, no wrapping. At each integer tick imagine removing red only and count newly visible blue pixels (covered by red but NOT green immediately before removal). At what tick is this count largest? Return five ticks in a JSON array, tolerance 10 ticks.""",
            images,
            truth,
        )
        return
    save(
        f"reveal{c}",
        """The photo is context. Each following image has three separate equal 201 by 201 pixel panels enlarged 3x. Align their centers exactly. Blue is the rear target. Red and green are opaque blockers. First rotate the green panel 90 degrees clockwise around its panel center. Keep it rotated throughout. Stack all panels. Now remove red alone. What percentage of ALL blue target pixels become newly visible in each example? Gray grid and background are transparent. Return JSON [p1,p2,p3,p4,p5], tolerance 10 percentage points.""",
        images,
        truth,
    )


if __name__ == "__main__":
    for clip, ids in [(0, [4, 13, 15, 33, 23]), (6, [28, 30, 31, 7, 9])]:
        _, objects, images = frame(clip, 0)
        for mode, seed in [
            ("impact", 725),
            ("spin", 937),
            ("freeze", 174),
            ("exposure", 881),
            ("brake", 918),
        ]:
            collision(
                clip, ids, objects, images[0], np.random.default_rng(seed + clip), mode
            )
        collision(
            f"{clip}b",
            ids,
            objects,
            images[0],
            np.random.default_rng(2704 + clip),
            "freeze",
        )
        for dynamic in (False, True):
            reveal(clip, ids + [24] if clip == 6 else ids, objects, images[0], dynamic)
