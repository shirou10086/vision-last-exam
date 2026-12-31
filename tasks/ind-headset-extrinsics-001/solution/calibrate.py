"""Estimate a single rigid mount using all of the relative body motions."""

import json
import sys
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.spatial.transform import Rotation

INITIAL = np.array([639.5, 511.5, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0])


def lens(z):
    def radius(r):
        return 512 * brentq(
            lambda b: (
                b * np.polynomial.polynomial.polyval(b * b, z[4:]) - np.deg2rad(r)
            ),
            0,
            1.3,
        )

    return np.r_[z[:2], [radius(d) for d in (20, 40, 60, 70)]]


def ray(uv, optics):
    # Fit the inverse radial mapping in normalized pixel coordinates.
    c = optics[:2]
    q = (uv - c) / 512
    t = optics[2:4]
    p = q - (q * q).sum(1, keepdims=True) * t - 2 * q * (q @ t)[:, None]
    r = np.linalg.norm(p, axis=1)
    a = r * np.polynomial.polynomial.polyval(r * r, optics[4:])
    return np.column_stack([p * (np.sin(a) / np.maximum(r, 1e-9))[:, None], np.cos(a)])


def features(root):
    sift = cv2.SIFT_create(nfeatures=2400, contrastThreshold=0.012)
    frames = []
    for i in range(32):
        img = cv2.imread(str(root / f"view{i:02}.jpg"), 0)
        keypoints, d = sift.detectAndCompute(img, None)
        v = np.array([k.pt for k in keypoints])
        frames.append((v, d))
    return frames


def match(a, b, limit=630):
    x, d = a
    y, e = b
    inside_a, inside_b = [
        np.linalg.norm(v - INITIAL[:2], axis=1) < limit for v in (x, y)
    ]
    paired = [
        (m.queryIdx, m.trainIdx)
        for m, n in cv2.BFMatcher().knnMatch(d, e, k=2)
        if m.distance < 0.74 * n.distance
        and inside_a[m.queryIdx]
        and inside_b[m.trainIdx]
    ]
    if len(paired) < 12:
        return None
    i, j = np.array(paired).T
    return x[i], y[j]


def image_graph(frames):
    omega = np.zeros((32, 32, 3))
    count = np.zeros((32, 32))
    for i, j in combinations(range(32), 2):
        pair = match(frames[i], frames[j], 512 * np.arccos(0.53))
        if pair is None:
            continue
        a, b = [v[:, :2] / v[:, 2:] for v in (ray(uv, INITIAL) for uv in pair)]
        E, mask = cv2.findEssentialMat(a, b, np.eye(3), cv2.USAC_MAGSAC, 0.999, 0.003)
        if E is None or E.shape != (3, 3):
            continue
        n, R, _, _ = cv2.recoverPose(E, a, b, np.eye(3), mask=mask)
        if n >= 10:
            omega[i, j] = Rotation.from_matrix(R).as_rotvec()
            omega[j, i] = -omega[i, j]
            count[i, j] = count[j, i] = n
    return omega, count


def body_graph(poses, phase):
    R = Rotation.from_matrix(np.array(poses)[phase::20, :, :3]).as_matrix()
    A = np.einsum("jba,ibc->ijac", R, R)
    return Rotation.from_matrix(A.reshape(-1, 3, 3)).as_rotvec().reshape(8, 8, 3)


def candidates(target, D, count, width=500, limit=np.inf):
    # Start with most separated pair, then farthest-point traversal.
    visit = [int(np.argmax(target) // 8)]
    while len(visit) < 8:
        visit.append(int(np.argmax(np.min(target[visit], axis=0))))
    table = target[np.ix_(visit, visit)]
    errors = np.log1p(((D - table[:, :, None, None]) / 0.005) ** 2).clip(max=5)
    errors = np.where(count > 0, errors, 4)
    seq = np.arange(32)[:, None]
    cost = np.zeros(32)
    for i in range(1, 8):
        c = errors[i, np.arange(i), seq]
        score = cost[:, None] + c.sum(axis=1)
        score[np.arange(len(seq))[:, None], seq] = np.inf
        m = min(width, np.sum(score < limit))
        if m == 0:
            return np.empty((0, 8), dtype=int), np.empty(0)
        ind = np.argpartition(score.ravel(), m - 1)[:m]
        row, col = np.unravel_index(ind, score.shape)
        seq = np.column_stack([seq[row], col])
        cost = score[row, col]
        if np.isfinite(limit) and i >= 1 and i < 7:
            # Lower bound from all edges incident on this prefix. Relax
            # injectivity for unassigned vertices and omit their mutual edges.
            lower = cost.copy()
            for j in range(i + 1, 8):
                relative = errors[j, np.arange(i + 1), seq]
                lower += relative.sum(axis=1).min(axis=1)
            keep = lower < limit
            seq, cost = seq[keep], cost[keep]
    rank = np.argsort(cost)
    return seq[rank][:, np.argsort(visit)], cost[rank]


def recover_order(frames, meta):
    omega, count = image_graph(frames)
    D = np.linalg.norm(omega, axis=-1)
    winners = []
    for phase in range(10):
        fit = 0
        order = []
        for poses in meta["poses"].values():
            target = np.linalg.norm(body_graph(poses, phase), axis=-1)
            seq, cost = candidates(target, D, count)
            fit += cost[0]
            order.extend(seq[0].tolist())
        winners.append((fit, phase, order))
        print("phase", phase, "cost", fit)
    best, phase, order = min(winners)
    assert len(set(order)) == 32
    # Certify the discrete optimum. All additional edges have nonnegative
    # cost. Keep every partial embedding cheaper than the cutoff.
    for candidate_phase in range(10):
        for i, poses in enumerate(meta["poses"].values()):
            target = np.linalg.norm(body_graph(poses, candidate_phase), axis=-1)
            if candidate_phase == phase:
                seq, cost = candidates(target, D, count)
                threshold = cost[0] + 1
            else:
                threshold = best / 4 + 1
            seq, cost = candidates(target, D, count, width=np.inf, limit=threshold)
            if candidate_phase == phase:
                assert len(seq) == 1 and seq[0].tolist() == order[8 * i : 8 * i + 8]
            else:
                assert len(seq) == 0
    print("Certified unique angle graph assignment", phase, order)
    return order


def collect(frames, meta, order):
    for s, bodies in enumerate(meta["poses"].values()):
        poses = np.tile(np.eye(4), (150, 1, 1))
        poses[:, :3] = bodies
        for i, j in combinations(range(8), 2):
            pair = match(frames[order[8 * s + i]], frames[order[8 * s + j]])
            if pair is None:
                continue
            body = (
                np.linalg.inv(poses[20 * j : 20 * j + 10]) @ poses[20 * i : 20 * i + 10]
            )
            yield s, body[:, :3, :3], body[:, :3, 3], *pair


def initialize(pairs):
    u = []
    v = []
    weights = []
    for _, A, _, x, y in pairs:
        a, b = [z[:, :2] / z[:, 2:] for z in (x, y)]
        E, mask = cv2.findEssentialMat(a, b, np.eye(3), cv2.USAC_MAGSAC, 0.999, 0.003)
        if E is None or E.shape != (3, 3):
            continue
        n, R, _, _ = cv2.recoverPose(E, a, b, np.eye(3), mask=mask)
        if n >= 10:
            u.append(Rotation.from_matrix(A).as_rotvec())
            v.append(Rotation.from_matrix(R).as_rotvec())
            weights.append(n)
    print("usable relative rotations", len(u))
    candidates = [
        Rotation.align_vectors(motions, v, weights=weights)
        for motions in np.array(u).transpose(1, 0, 2)
    ]
    scores = np.array([c[1] for c in candidates]) / np.sqrt(sum(weights))
    phase = int(np.argmin(scores))
    print("weighted rotation residuals (rad)", scores)
    return phase, candidates[phase][0].as_rotvec()


def central(pairs):
    for i, A, b, x, y in pairs:
        u, v = ray(x, INITIAL), ray(y, INITIAL)
        m = (u[:, 2] > 0.53) & (v[:, 2] > 0.53)
        if m.sum() >= 12:
            yield i, A, b, u[m], v[m]


def solve(pairs):
    phase, init = initialize(list(central(pairs)))
    z = np.r_[init, np.zeros(3), INITIAL]
    A = np.stack([p[1][phase] for p in pairs])
    b = np.stack([p[2][phase] for p in pairs])
    ids = np.repeat(np.arange(len(A)), [len(p[3]) for p in pairs])
    a = np.concatenate([p[3][:, :2] for p in pairs])
    d = np.concatenate([p[4][:, :2] for p in pairs])
    for scale, step in [(0.008, 6), (0.003, 4), (0.0015, 2), (0.001, 1)]:
        k = ids[::step]

        def residual(z, step=step, k=k):
            Q = Rotation.from_rotvec(z[:3]).as_matrix()
            center = z[3:6]
            x = ray(a[::step], z[6:])
            y = ray(d[::step], z[6:])
            t = (b + A @ center - center) @ Q
            t /= np.maximum(1e-8, np.linalg.norm(t, axis=1, keepdims=True))
            v = np.einsum("nij,nj->ni", (Q.T @ A @ Q)[k], x)
            n = np.cross(v, y)
            return (t[k] * n).sum(1) / np.maximum(
                0.12, np.linalg.norm(np.cross(v, t[k]), axis=1)
            )

        result = least_squares(
            residual, z, loss="cauchy", f_scale=scale, x_scale="jac", max_nfev=30
        )
        z = result.x
        print("pass", scale, z, np.median(abs(result.fun)) * 512)
    return phase, z


if __name__ == "__main__":
    cv2.setNumThreads(2)
    root = Path(sys.argv[1])
    meta = json.loads((root / "motion.json").read_text())
    frames = features(root)
    order = recover_order(frames, meta)
    pairs = list(collect(frames, meta, order))
    print("matches", len(pairs), sum(len(p[3]) for p in pairs))
    phase, result = solve(pairs)
    answer = {
        "lens_px": lens(result[6:]).tolist(),
        "order": order,
        "phase": phase,
        "center_mm": (result[3:6] * 1000).tolist(),
        "quaternion_wxyz": np.roll(
            Rotation.from_rotvec(result[:3]).as_quat(), 1
        ).tolist(),
    }
    print(answer)
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
