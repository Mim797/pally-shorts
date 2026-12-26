#!/usr/bin/env python3
"""Hide the face (face only) with a smooth feathered skin-tone fill."""
import json
import math
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
INPUT = os.path.join(HERE, "input.mp4")
OUT_DIR = os.path.join(REPO, "out", "facemask")
OUT_MP4 = os.path.join(OUT_DIR, "facemask.mp4")
SAMPLES = [0, 10, 45, 180, 300, 396, 420, 500, 600, 655]
DIAG = [180, 300, 396, 420, 448, 456, 464, 472, 480, 500, 504, 520, 544, 560, 592, 608, 624, 655]

FACE_OVAL = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379,
    378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127,
    162, 21, 54, 103, 67, 109,
]

NPTS = 64


def resample(poly, k=NPTS):
    """Uniformly resample a closed polygon to k points by arc length."""
    p = poly.astype(np.float32).reshape(-1, 2)
    q = np.vstack([p, p[:1]])
    d = np.linalg.norm(np.diff(q, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(d)])
    total = cum[-1]
    if total <= 1e-6:
        return np.repeat(p[:1], k, axis=0).astype(np.float32)
    s = np.linspace(0.0, total, k, endpoint=False)
    return np.stack([np.interp(s, cum, q[:, 0]), np.interp(s, cum, q[:, 1])], axis=1).astype(np.float32)


def poly_from_landmarks(lm, W, H):
    """Convex hull of all face landmarks, slightly widened and stretched down."""
    allpts = np.array([[lm[k].x * W, lm[k].y * H] for k in range(len(lm))], np.float32)
    hull = cv2.convexHull(allpts).reshape(-1, 2)
    if cv2.contourArea(hull) <= 30:
        return None
    y0 = hull[:, 1].min()
    x0, x1 = hull[:, 0].min(), hull[:, 0].max()
    cx = (x0 + x1) / 2.0
    pts = hull.copy()
    pts[:, 0] = cx + (hull[:, 0] - cx) * 1.06
    pts[:, 1] = y0 + (hull[:, 1] - y0) * 1.15
    return resample(pts.astype(np.float32))


def shift_lk(poly, g_from, g_to, width):
    """Shift polygon by optical flow (median + per-point deformation)."""
    p = poly.reshape(-1, 1, 2).astype(np.float32)
    p2, st, _ = cv2.calcOpticalFlowPyrLK(
        g_from, g_to, p, None,
        winSize=(21, 21), maxLevel=3,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
    )
    st = st.reshape(-1).astype(bool)
    if p2 is not None and st.sum() >= max(3, len(p) // 3):
        d = p2.reshape(-1, 2) - poly
        med = np.median(d[st], axis=0)
        if np.linalg.norm(med) < 0.25 * width:
            dd = np.where(st[:, None], 0.6 * d + 0.4 * med[None, :], med[None, :])
            return (poly + dd).astype(np.float32), True
    return poly.copy(), False


def expand_to_box(poly, box, W, H):
    """Grow the polygon (per axis) so it covers the face-detection box."""
    if box is None or poly is None:
        return poly
    px0, py0 = float(poly[:, 0].min()), float(poly[:, 1].min())
    px1, py1 = float(poly[:, 0].max()), float(poly[:, 1].max())
    pw, ph = max(1.0, px1 - px0), max(1.0, py1 - py0)
    bx0, by0, bx1, by1 = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    if (by1 - by0) > 2.2 * ph or (bx1 - bx0) > 2.2 * pw:
        return poly
    nx0, ny0 = min(px0, bx0), min(py0, by0)
    nx1, ny1 = max(px1, bx1), max(py1, by1)
    out = poly.copy()
    out[:, 0] = nx0 + (poly[:, 0] - px0) * ((nx1 - nx0) / pw)
    out[:, 1] = ny0 + (poly[:, 1] - py0) * ((ny1 - ny0) / ph)
    return out.astype(np.float32)


def poly_stats(p):
    c = p.mean(axis=0)
    s = math.sqrt(max(1.0, cv2.contourArea(p.astype(np.float32))))
    return c, s


def main():
    if not os.path.exists(INPUT):
        print("ERROR: missing input", INPUT)
        sys.exit(1)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "samples"), exist_ok=True)

    import mediapipe as mp

    cap = cv2.VideoCapture(INPUT)
    if not cap.isOpened():
        print("ERROR: cannot open input")
        sys.exit(1)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    grays = []
    polys = []
    detboxes = []
    diag = {}
    fm = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.3,
        min_tracking_confidence=0.3,
    )
    fd = mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.3)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = fm.process(rgb)
        poly = None
        if res.multi_face_landmarks:
            lm = res.multi_face_landmarks[0].landmark
            poly = poly_from_landmarks(lm, W, H)
            if len(polys) in DIAG:
                diag[len(polys)] = {
                    "l10": [round(lm[10].x * W, 1), round(lm[10].y * H, 1)],
                    "l152": [round(lm[152].x * W, 1), round(lm[152].y * H, 1)],
                    "l1": [round(lm[1].x * W, 1), round(lm[1].y * H, 1)],
                    "poly_top": round(float(poly[:, 1].min()), 1),
                    "poly_bot": round(float(poly[:, 1].max()), 1),
                }
        dres = fd.process(rgb)
        box = None
        if dres.detections:
            bb = dres.detections[0].location_data.relative_bounding_box
            box = (max(0.0, bb.xmin), max(0.0, bb.ymin), min(1.0, bb.xmin + bb.width), min(1.0, bb.ymin + bb.height))
        detboxes.append(box)
        if len(polys) in DIAG and box is not None:
            diag.setdefault(len(polys), {})["det"] = [round(box[0] * W, 1), round(box[1] * H, 1), round(box[2] * W, 1), round(box[3] * H, 1)]
        if poly is not None:
            poly = expand_to_box(poly, box, W, H)
        polys.append(poly)
        grays.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    cap.release()
    fm.close()
    fd.close()
    N = len(polys)
    print(f"frames read: {N} ({W}x{H} @ {fps:.2f} fps)")
    if N == 0:
        print("ERROR: no frames")
        sys.exit(1)

    detected = [i for i, p in enumerate(polys) if p is not None]
    print(f"face detected on {len(detected)}/{N} frames")

    if len(detected) > 4:
        static_fm = None
        cap = cv2.VideoCapture(INPUT)
        suspects = set()
        for k, i in enumerate(detected):
            lo, hi = max(0, k - 4), min(len(detected), k + 5)
            neigh = [detected[j] for j in range(lo, hi) if detected[j] != i]
            if len(neigh) < 3:
                continue
            c, s = poly_stats(polys[i])
            cs = np.array([poly_stats(polys[j])[0] for j in neigh])
            ss = np.array([poly_stats(polys[j])[1] for j in neigh])
            mc = np.median(cs, axis=0)
            ms = np.median(ss)
            if np.linalg.norm(c - mc) > 0.30 * ms or s < 0.65 * ms or s > 1.55 * ms:
                suspects.add(i)
        fixed = 0
        dropped = 0
        for i in sorted(suspects):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, frame = cap.read()
            if not ok:
                polys[i] = None
                dropped += 1
                continue
            if static_fm is None:
                static_fm = mp.solutions.face_mesh.FaceMesh(
                    static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                    min_detection_confidence=0.3,
                )
            res = static_fm.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            newpoly = None
            if res.multi_face_landmarks:
                newpoly = poly_from_landmarks(res.multi_face_landmarks[0].landmark, W, H)
            if newpoly is not None:
                lo = max(0, i - 6)
                hi = min(N, i + 7)
                neigh = [polys[j] for j in range(lo, hi) if j != i and polys[j] is not None]
                if neigh:
                    cs = np.array([poly_stats(p)[0] for p in neigh])
                    ss = np.array([poly_stats(p)[1] for p in neigh])
                    mc = np.median(cs, axis=0)
                    ms = np.median(ss)
                    c, s = poly_stats(newpoly)
                    if np.linalg.norm(c - mc) <= 0.30 * ms and 0.65 * ms <= s <= 1.55 * ms:
                        polys[i] = newpoly
                        fixed += 1
                        continue
                else:
                    polys[i] = newpoly
                    fixed += 1
                    continue
            polys[i] = None
            dropped += 1
        cap.release()
        if static_fm is not None:
            static_fm.close()
        print(f"outliers: {len(suspects)} suspect, {fixed} re-detected, {dropped} dropped to flow")
        detected = [i for i, p in enumerate(polys) if p is not None]

    fallback = []
    if not detected:
        print("WARNING: no face detected in any frame; using a fixed central oval")
        cx, cy = W * 0.5, H * 0.46
        rx, ry = W * 0.19, H * 0.30
        ang = np.linspace(0, 2 * math.pi, NPTS, endpoint=False)
        base = np.stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)], axis=1).astype(np.float32)
        polys = [base.copy() for _ in range(N)]
        fallback = list(range(N))
    else:
        f0 = detected[0]
        p = polys[f0].copy()
        for k in range(f0 - 1, -1, -1):
            if grays[k].mean() >= 6:
                p, _ = shift_lk(p, grays[k + 1], grays[k], W)
            polys[k] = p.copy()
            fallback.append(k)
        for di in range(len(detected) - 1):
            a, b = detected[di], detected[di + 1]
            if b - a <= 1:
                continue
            L = b - a
            fwd = [polys[a]]
            for k in range(a, b - 1):
                p, _ = shift_lk(fwd[-1], grays[k], grays[k + 1], W)
                fwd.append(p)
            bwd = {b: polys[b]}
            p = polys[b].copy()
            for k in range(b, a + 1, -1):
                p, _ = shift_lk(p, grays[k], grays[k - 1], W)
                bwd[k - 1] = p
            for t in range(1, L):
                w = t / L
                polys[a + t] = ((1 - w) * fwd[t] + w * bwd[a + t]).astype(np.float32)
                fallback.append(a + t)
        fl = detected[-1]
        p = polys[fl].copy()
        for k in range(fl + 1, N):
            if grays[k].mean() >= 6:
                p, _ = shift_lk(p, grays[k - 1], grays[k], W)
            polys[k] = p.copy()
            fallback.append(k)
    fallback = sorted(set(fallback))
    for i in fallback:
        if detboxes[i] is not None:
            polys[i] = expand_to_box(polys[i], detboxes[i], W, H)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ERROR: ffmpeg not found")
        sys.exit(1)
    cmd = [
        ffmpeg, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps}", "-i", "-",
        "-i", INPUT,
        "-map", "0:v:0", "-map", "1:a?",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-movflags", "+faststart",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(INPUT)
    k5 = np.ones((5, 5), np.uint8)
    sample_imgs = {}
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        poly = polys[i]
        mask = np.zeros((H, W), np.uint8)
        cv2.fillPoly(mask, [poly.astype(np.int32)], 255)

        parea = cv2.contourArea(poly.astype(np.float32))
        pdiam = 2.0 * math.sqrt(max(1.0, parea) / math.pi)
        pad = max(2, int(round(0.06 * pdiam)))
        mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1)))

        core = cv2.erode(mask, k5, iterations=2)
        sel = core > 0
        if sel.sum() < 40:
            sel = mask > 0
        if sel.sum() == 0:
            skin = np.array([0, 0, 0], np.float32)
            area = 1.0
        else:
            skin = frame[sel].reshape(-1, 3).mean(axis=0).astype(np.float32)
            area = float(sel.sum() * 3.0)

        diameter = max(8.0, 2.0 * math.sqrt(area / math.pi))
        sigma_big = max(3.0, diameter * 0.22)
        blurred = cv2.GaussianBlur(frame, (0, 0), sigma_big)

        flat = np.empty_like(frame)
        flat[:] = np.clip(skin, 0, 255).astype(np.uint8)
        fill = cv2.addWeighted(blurred, 0.45, flat, 0.55, 0)

        alpha = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (0, 0), 1.0)
        alpha = np.clip(alpha, 0, 1)
        a3 = alpha[:, :, None]
        out = (frame.astype(np.float32) * (1.0 - a3) + fill.astype(np.float32) * a3).astype(np.uint8)

        if i in SAMPLES:
            before = frame.copy()
            cv2.polylines(before, [poly.astype(np.int32)], True, (0, 0, 255), 1)
            sample_imgs[i] = np.hstack([before, out])
        proc.stdin.write(out.tobytes())
        i += 1
    cap.release()
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print("ERROR: ffmpeg failed with code", rc)
        sys.exit(1)

    for i, img in sample_imgs.items():
        cv2.imwrite(os.path.join(OUT_DIR, "samples", f"frame_{i:04d}.png"), img)

    report = {
        "frames": N,
        "width": W,
        "height": H,
        "fps": round(fps, 3),
        "detected": len(detected),
        "fallback_count": len(fallback),
        "fallback_frames": fallback,
        "first_detected": detected[0] if detected else None,
        "last_detected": detected[-1] if detected else None,
        "diag": diag,
    }
    with open(os.path.join(OUT_DIR, "report.json"), "w") as f:
        json.dump(report, f)
    print("fallback frames:", len(fallback), "(first %s)" % (fallback[0] if fallback else None))
    print("wrote", OUT_MP4, os.path.getsize(OUT_MP4), "bytes")


if __name__ == "__main__":
    main()
