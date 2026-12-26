#!/usr/bin/env python3
"""Hide the face (face outline only) for the first 600 frames of input2.mp4.

Per sampled frame:
  1. MediaPipe FaceMesh (video mode) on the full frame -> face-oval
     landmarks (FACE_OVAL indices of the 468/478-point mesh) -> face polygon,
     resampled to a fixed 64 points. Nothing outside the oval (no hair,
     no neck) is touched.
  2. If FaceMesh finds no face, OpenCV YuNet (full-res) finds the face bbox,
     then FaceMesh is tried again on an enlarged crop of that box for the
     exact face oval; if that fails too, an ellipse inside the YuNet box is
     used. Polygons are aligned and smoothed over time; smoothing resets at
     scene cuts.
  3. Detection every 2nd frame (15 fps); frames between detections are
     filled by optical flow (cv2.calcOpticalFlowPyrLK) blended
     forward/backward (never across a scene cut), capped at MAX_PROP frames
     from each good detection.
  4. Frames 0..599: feathered mask (gaussian ~1.2 px) filled with heavy
     blur of the frame mixed with the flat mean skin colour inside the mask
     (no pixelation).
  5. Frames 600+ stay exactly as they are; the whole file is encoded to
     H.264/yuv420p with the original audio (ffmpeg).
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
INPUT = os.path.join(HERE, "input2.mp4")
YUNET = os.path.join(HERE, "yunet.onnx")
OUT_DIR = os.path.join(REPO, "out", "facemask2")
OUT_MP4 = os.path.join(OUT_DIR, "facemask2.mp4")

PROCESS_FRAMES = 600
DET_W = 360
DET_STEP = 2
MAX_PROP = 12
NPTS = 64
SAMPLES = [0, 60, 300, 375, 420, 450, 500, 570, 599, 600, 700]
CHECK_FRAMES = [60, 300, 500, 700, 900, 1200]

FACE_OVAL = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379,
    378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127,
    162, 21, 54, 103, 67, 109,
]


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


def align(poly, ref):
    """Roll polygon points so the vertex order matches ref (keeps winding)."""
    k = len(poly)
    best, bs = None, 0
    for s in range(k):
        d = float(np.mean(np.sum((np.roll(poly, s, axis=0) - ref) ** 2, axis=1)))
        if best is None or d < best:
            best, bs = d, s
    return np.roll(poly, bs, axis=0)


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
    DW = DET_W
    DH = int(round(H * DET_W / float(W)))
    sx = W / float(DW)
    sy = H / float(DH)

    # ---------- pass 1: detection on the first PROCESS_FRAMES frames ----------
    grays = []
    det_polys = {}
    det_src = {}
    det_failed = []
    fm = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.3,
        min_tracking_confidence=0.3,
    )
    fm_static = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=True,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.3,
    )
    yunet = None
    if os.path.exists(YUNET):
        yunet = cv2.FaceDetectorYN.create(YUNET, "", (W, H), score_threshold=0.5, nms_threshold=0.3, top_k=50)
        print("YuNet face detector loaded")
    else:
        print("WARNING: yunet.onnx missing; relying on FaceMesh only")
    ang0 = np.linspace(0, 2 * math.pi, NPTS, endpoint=False)
    prev = None
    i = 0
    while i < PROCESS_FRAMES:
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(frame, (DW, DH), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        grays.append(gray)
        if i % DET_STEP == 0:
            # scene cut since the last sampled frame: don't carry smoothing
            for k in range(max(1, i - DET_STEP + 1), i + 1):
                if float(np.abs(grays[k].astype(np.int16) - grays[k - 1].astype(np.int16)).mean()) > 20.0:
                    prev = None
                    break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            poly = None
            src_name = None
            # 1) FaceMesh face-oval on the full-resolution frame
            res = fm.process(rgb)
            if res.multi_face_landmarks:
                lm = res.multi_face_landmarks[0].landmark
                pts = np.array(
                    [[lm[k].x * W / sx, lm[k].y * H / sy] for k in FACE_OVAL], np.float32
                )
                if cv2.contourArea(pts) > 30:
                    poly = resample(pts)
                    src_name = "mesh"
            # 2) YuNet face detector fallback (far/small faces)
            if poly is None and yunet is not None:
                _, faces = yunet.detect(frame)
                if faces is not None and len(faces) > 0:
                    fbest = max(faces, key=lambda r: float(r[-1]))
                    fx, fy, fw, fh = [float(v) for v in fbest[:4]]
                    # 2a) exact face oval: FaceMesh on an enlarged crop of the box
                    pad = 0.6 * max(fw, fh)
                    x0 = int(max(0, fx - pad))
                    y0 = int(max(0, fy - pad))
                    x1 = int(min(W, fx + fw + pad))
                    y1 = int(min(H, fy + fh + pad))
                    cw, ch = x1 - x0, y1 - y0
                    if cw > 16 and ch > 16:
                        crop = frame[y0:y1, x0:x1]
                        sc = 480.0 / float(cw)
                        sc = min(sc, 3.0)
                        cs = cv2.resize(crop, (int(cw * sc), int(ch * sc)), interpolation=cv2.INTER_CUBIC)
                        rc = fm_static.process(cv2.cvtColor(cs, cv2.COLOR_BGR2RGB))
                        if rc.multi_face_landmarks:
                            lm = rc.multi_face_landmarks[0].landmark
                            pts = np.array(
                                [[(x0 + lm[k].x * cw) / sx, (y0 + lm[k].y * ch) / sy] for k in FACE_OVAL],
                                np.float32,
                            )
                            area_full = cv2.contourArea(pts) * sx * sy
                            if 0.45 * fw * fh < area_full < 1.3 * fw * fh:
                                poly = resample(pts)
                                src_name = "mesh_crop"
                    # 2b) ellipse inside the YuNet box
                    if poly is None:
                        cx = (fx + fw / 2.0) / sx
                        cy = (fy + fh / 2.0 + 0.03 * fh) / sy
                        rx = 0.44 * fw / sx
                        ry = 0.47 * fh / sy
                        if rx > 8 and ry > 8:
                            poly = np.stack(
                                [cx + rx * np.cos(ang0), cy + ry * np.sin(ang0)], axis=1
                            ).astype(np.float32)
                            src_name = "yunet"
            if poly is not None:
                if prev is not None:
                    poly = align(poly, prev)
                    poly = (0.7 * poly + 0.3 * prev).astype(np.float32)
                det_polys[i] = poly
                det_src[i] = src_name
                prev = poly
            else:
                det_failed.append(i)
        i += 1
    cap.release()
    fm.close()
    fm_static.close()
    N = len(grays)
    print(f"processed frames: {N} of {PROCESS_FRAMES} ({W}x{H} @ {fps:.2f} fps, det {DW}x{DH})")
    if N == 0:
        print("ERROR: no frames")
        sys.exit(1)

    detected = sorted(det_polys)
    scheduled = list(range(0, N, DET_STEP))
    mesh_n = sum(1 for k in detected if det_src.get(k) == "mesh")
    crop_n = sum(1 for k in detected if det_src.get(k) == "mesh_crop")
    yu_n = sum(1 for k in detected if det_src.get(k) == "yunet")
    print(f"detection: {len(detected)}/{len(scheduled)} sampled frames ok (mesh {mesh_n}, mesh_crop {crop_n}, yunet_ellipse {yu_n}), {len(det_failed)} failed")

    # ---------- pass 2: fill between detections / failed frames ----------
    # scene-cut map: cut_at[k] is True when frame k starts a new shot
    cut_at = [False] * N
    cuts_n = 0
    for k in range(1, N):
        if float(np.abs(grays[k].astype(np.int16) - grays[k - 1].astype(np.int16)).mean()) > 20.0:
            cut_at[k] = True
            cuts_n += 1
    C = [0] * (N + 1)
    for k in range(1, N):
        C[k] = C[k - 1] + (1 if cut_at[k] else 0)
    C[N] = C[N - 1]
    print("scene cuts in masked part:", cuts_n, [k for k in range(N) if cut_at[k]])
    polys = [det_polys.get(k) for k in range(N)]
    fallback = []
    if not detected:
        print("WARNING: no face detected in any frame; using a fixed central oval")
        cx, cy = DW * 0.5, DH * 0.46
        rx, ry = DW * 0.19, DH * 0.30
        ang = np.linspace(0, 2 * math.pi, NPTS, endpoint=False)
        base = np.stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)], axis=1).astype(np.float32)
        polys = [base.copy() for _ in range(N)]
        fallback = list(range(N))
    else:
        # start gap: propagate backwards from first detection
        f0 = detected[0]
        p = polys[f0].copy()
        for k in range(f0 - 1, -1, -1):
            if f0 - k <= MAX_PROP and grays[k].mean() >= 6:
                p, _ = shift_lk(p, grays[k + 1], grays[k], DW)
            polys[k] = p.copy()
            fallback.append(k)
        # interior gaps (between two detections): forward + backward flow, blended;
        # propagation is capped at MAX_PROP frames from each good detection and
        # never crosses a scene cut
        for di in range(len(detected) - 1):
            a, b = detected[di], detected[di + 1]
            if b - a <= 1:
                continue
            L = b - a
            fn = min(L - 1, MAX_PROP)
            bn = min(L - 1, MAX_PROP)
            fwd = [polys[a]]
            for k in range(a, a + fn):
                p, _ = shift_lk(fwd[-1], grays[k], grays[k + 1], DW)
                fwd.append(p)
            bwd = {b: polys[b]}
            p = polys[b].copy()
            for k in range(b, b - bn, -1):
                p, _ = shift_lk(p, grays[k], grays[k - 1], DW)
                bwd[k - 1] = p
            for t in range(1, L):
                left_ok = (C[a + t] - C[a]) == 0      # no cut between a and a+t
                right_ok = (C[b] - C[a + t]) == 0     # no cut between a+t and b
                if left_ok and right_ok and t <= fn and (L - t) <= bn:
                    w = t / L
                    polys[a + t] = ((1 - w) * fwd[min(t, fn)] + w * bwd[a + t]).astype(np.float32)
                elif left_ok and t <= fn:
                    polys[a + t] = fwd[t].copy()
                elif right_ok and (L - t) <= bn:
                    polys[a + t] = bwd[a + t].copy()
                elif left_ok and right_ok:
                    polys[a + t] = (fwd[fn] if t <= L // 2 else bwd[b - bn]).copy()
                elif left_ok:
                    polys[a + t] = fwd[min(t, fn)].copy()
                elif right_ok:
                    polys[a + t] = bwd[max(a + t, b - bn)].copy()
                else:
                    polys[a + t] = (fwd[fn] if t <= L // 2 else bwd[b - bn]).copy()
                fallback.append(a + t)
        # end gap
        fl = detected[-1]
        p = polys[fl].copy()
        for k in range(fl + 1, N):
            if k - fl <= MAX_PROP and grays[k].mean() >= 6:
                p, _ = shift_lk(p, grays[k - 1], grays[k], DW)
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
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps:.6f}", "-i", "-",
        "-i", INPUT,
        "-map", "0:v:0", "-map", "1:a?",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(INPUT)
    k5 = np.ones((5, 5), np.uint8)
    sw, sh = max(1, W // 4), max(1, H // 4)
    sample_imgs = {}
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i < N:
            poly = polys[i] * np.array([sx, sy], np.float32)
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
            fs = cv2.resize(frame, (sw, sh), interpolation=cv2.INTER_AREA)
            bs = cv2.GaussianBlur(fs, (0, 0), max(1.0, sigma_big / 4.0))
            blurred = cv2.resize(bs, (W, H), interpolation=cv2.INTER_LINEAR)

            flat = np.empty_like(frame)
            flat[:] = np.clip(skin, 0, 255).astype(np.uint8)
            fill = cv2.addWeighted(blurred, 0.45, flat, 0.55, 0)

            alpha = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (0, 0), 1.2)
            alpha = np.clip(alpha, 0, 1)
            a3 = alpha[:, :, None]
            out = (frame.astype(np.float32) * (1.0 - a3) + fill.astype(np.float32) * a3).astype(np.uint8)
        else:
            out = frame

        if i in SAMPLES:
            before = frame.copy()
            if i < N:
                cv2.polylines(before, [poly.astype(np.int32)], True, (0, 0, 255), 2)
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

    # ---------- verify ----------
    def read_frame(path, idx):
        c = cv2.VideoCapture(path)
        c.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, f = c.read()
        c.release()
        return f if ok else None

    checks = {}
    for idx in CHECK_FRAMES:
        a = read_frame(INPUT, idx)
        b = read_frame(OUT_MP4, idx)
        if a is None or b is None:
            checks[str(idx)] = None
        else:
            checks[str(idx)] = round(float(np.abs(a.astype(np.float32) - b.astype(np.float32)).mean()), 3)

    out_cap = cv2.VideoCapture(OUT_MP4)
    out_frames = int(out_cap.get(cv2.CAP_PROP_FRAME_COUNT))
    out_fps = out_cap.get(cv2.CAP_PROP_FPS)
    out_cap.release()

    report = {
        "input": INPUT,
        "output": OUT_MP4,
        "output_bytes": os.path.getsize(OUT_MP4),
        "frames_in_output": out_frames,
        "fps": round(fps, 3),
        "width": W,
        "height": H,
        "masked_frames": N,
        "detection_every": DET_STEP,
        "detected_mesh": mesh_n,
        "detected_mesh_crop": crop_n,
        "detected_yunet_ellipse": yu_n,
        "detection_size": [DW, DH],
        "detected": len(detected),
        "detection_failed_sampled": len(det_failed),
        "detection_failed_frames": det_failed,
        "fallback_frames_count": len(fallback),
        "fallback_frames": fallback,
        "mean_abs_diff_by_frame": checks,
        "samples": SAMPLES,
    }
    with open(os.path.join(OUT_DIR, "report.json"), "w") as f:
        json.dump(report, f, indent=1)
    print("detection failed on sampled frames:", len(det_failed))
    print("interpolated/fallback frames:", len(fallback))
    print("mean abs diff:", checks)
    print("wrote", OUT_MP4, os.path.getsize(OUT_MP4), "bytes")


if __name__ == "__main__":
    main()
