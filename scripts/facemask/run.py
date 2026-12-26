#!/usr/bin/env python3
"""Hide the face (face only) with a smooth feathered skin-tone fill.

Per frame:
  1. MediaPipe FaceMesh (video mode) -> convex hull of all face landmarks
     (the bare face-oval misses nose/lips/chin in profile) -> face polygon,
     resampled to a fixed 64 points.
  2. If detection fails: propagate the nearest good polygon with median
     optical flow (cv2.calcOpticalFlowPyrLK); gaps between two good frames
     are blended between forward and backward propagation; dark frames keep
     the polygon unchanged.
  3. Feathered mask (gaussian blur ~2-3 px) filled with heavy blur of the
     frame mixed with the flat skin colour sampled inside the mask.
  4. Output H.264/yuv420p mp4 with the original audio (ffmpeg).
"""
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
SAMPLES = [0, 10, 45, 180, 420, 600]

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


def shift_lk(poly, g_from, g_to, width):
    """Shift polygon by the median optical flow of its points."""
    p = poly.reshape(-1, 1, 2).astype(np.float32)
    p2, st, _ = cv2.calcOpticalFlowPyrLK(
        g_from, g_to, p, None,
        winSize=(21, 21), maxLevel=3,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
    )
    st = st.reshape(-1).astype(bool)
    if p2 is not None and st.sum() >= 3:
        d = p2.reshape(-1, 2)[st] - poly[st]
        med = np.median(d, axis=0)
        if np.linalg.norm(med) < 0.25 * width:
            return (poly + med).astype(np.float32), True
    return poly.copy(), False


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

    # ---------- pass 1: detection ----------
    grays = []
    polys = []
    fm = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.3,
        min_tracking_confidence=0.3,
    )
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = fm.process(rgb)
        poly = None
        if res.multi_face_landmarks:
            lm = res.multi_face_landmarks[0].landmark
            # convex hull of every face-mesh landmark: the oval alone misses the
            # nose tip, lips and chin in profile frames
            allpts = np.array([[lm[k].x * W, lm[k].y * H] for k in range(len(lm))], np.float32)
            hull = cv2.convexHull(allpts).reshape(-1, 2)
            if cv2.contourArea(hull) > 30:
                # widen a touch, and stretch downward from the hairline so the
                # jaw and beard stay covered (top stays at the forehead)
                x0, y0 = hull[:, 0].min(), hull[:, 1].min()
                x1, y1 = hull[:, 0].max(), hull[:, 1].max()
                cx = (x0 + x1) / 2.0
                pts = hull.copy()
                pts[:, 0] = cx + (hull[:, 0] - cx) * 1.06
                pts[:, 1] = y0 + (hull[:, 1] - y0) * 1.15
                poly = resample(pts.astype(np.float32))
        polys.append(poly)
        grays.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    cap.release()
    fm.close()
    N = len(polys)
    print(f"frames read: {N} ({W}x{H} @ {fps:.2f} fps)")
    if N == 0:
        print("ERROR: no frames")
        sys.exit(1)

    detected = [i for i, p in enumerate(polys) if p is not None]
    print(f"face detected on {len(detected)}/{N} frames")

    # ---------- pass 2: fill gaps ----------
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
        # start gap: propagate backwards from first detection
        f0 = detected[0]
        p = polys[f0].copy()
        for k in range(f0 - 1, -1, -1):
            if grays[k].mean() < 6:
                pass  # dark frame: keep polygon as is
            else:
                p, _ = shift_lk(p, grays[k + 1], grays[k], W)
            polys[k] = p.copy()
            fallback.append(k)
        # interior and end gaps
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
        # end gap
        fl = detected[-1]
        p = polys[fl].copy()
        for k in range(fl + 1, N):
            if grays[k].mean() >= 6:
                p, _ = shift_lk(p, grays[k - 1], grays[k], W)
            polys[k] = p.copy()
            fallback.append(k)
    fallback = sorted(set(fallback))

    # ---------- pass 3: render ----------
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
    }
    with open(os.path.join(OUT_DIR, "report.json"), "w") as f:
        json.dump(report, f)
    print("fallback frames:", len(fallback), "(first %s)" % (fallback[0] if fallback else None))
    print("wrote", OUT_MP4, os.path.getsize(OUT_MP4), "bytes")


if __name__ == "__main__":
    main()
