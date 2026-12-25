"""Turn a still image into a moving shot.

Main effect: **depth parallax** ("3D photo"). A small open-source depth model
(Depth-Anything-V2-Small, Apache-2.0, runs locally via ONNX Runtime; free and
unlimited) estimates how far each pixel is. A virtual camera then moves through
the scene: near things move/grow more than far things, giving a 3D look.
Fallback: classic Ken Burns pan/zoom (no model needed).

Frames are rendered with OpenCV (sub-pixel smooth, no zoompan jitter) and piped
straight into ffmpeg.
"""

from __future__ import annotations

import logging
import math
import random
from pathlib import Path

import cv2
import numpy as np

from ... import ffmpeg
from ...config import get_settings

log = logging.getLogger(__name__)

DEPTH_URL = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"
DEPTH_FILE = "depth-anything-v2-small.onnx"
OVERSCAN = 1.18  # render from a slightly larger image so edges never show

CAMERAS = ["dolly_in", "dolly_out", "pan_left", "pan_right", "orbit", "float", "rise"]


def depth_model_path() -> Path:
    return get_settings().models_dir / DEPTH_FILE


def depth_available() -> bool:
    return depth_model_path().exists()


_session = None


def estimate_depth(img_rgb: np.ndarray) -> np.ndarray:
    """Return a depth map in [0,1] (1 = nearest) at the image's resolution."""
    global _session
    import onnxruntime as ort

    if _session is None:
        _session = ort.InferenceSession(str(depth_model_path()), providers=["CPUExecutionProvider"])
    h, w = img_rgb.shape[:2]
    size = 518  # model's native resolution (multiple of 14)
    x = cv2.resize(img_rgb, (size, size), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
    x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
    x = x.transpose(2, 0, 1)[None]
    inp = _session.get_inputs()[0].name
    d = _session.run(None, {inp: x})[0].squeeze().astype(np.float32)
    d = cv2.resize(d, (w, h), interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(d, 2), np.percentile(d, 98)
    d = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1)
    return cv2.bilateralFilter(d, 9, 0.1, 9)  # denoise, keep object edges


ZOOM_NEAR_GAIN = 0.55   # how much more near pixels zoom than far ones
SHIFT_GAIN = 2.0        # parallax strength for sideways/vertical moves


def _max_displacement(camera: str, width: int, height: int) -> float:
    """Largest difference in pixel motion between nearest and farthest depth."""
    worst = 0.0
    for i in range(21):
        z, dx, dy = _camera_params(camera, i / 20, width)
        shift = max(abs(dx), abs(dy)) * SHIFT_GAIN  # near in [-0.5, 0.5]
        zoom = max(width, height) / 2 * z * ZOOM_NEAR_GAIN
        worst = max(worst, shift + zoom)
    return worst


def prepare_depth(depth: np.ndarray, max_disp: float) -> np.ndarray:
    """Make the depth map safe for warping.

    Backward warping folds (duplicates thin objects) wherever displacement changes
    faster than 1 px per px, so blur proportionally to the largest displacement.
    Dilating first keeps foreground edges attached to their object; the stretch
    then happens in the background, which looks natural."""
    h, w = depth.shape
    small = cv2.resize(depth, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    sigma = float(np.clip(0.45 * max_disp, 3, 80)) / 4
    k = max(3, int(sigma) | 1)
    small = cv2.dilate(small, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    small = cv2.GaussianBlur(small, (0, 0), sigmaX=sigma)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def _cover(img: np.ndarray, w: int, h: int) -> np.ndarray:
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    nw, nh = max(w, round(iw * s)), max(h, round(ih * s))
    img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return img[y0:y0 + h, x0:x0 + w]


def _ease(t: float) -> float:
    return t * t * (3 - 2 * t)  # smoothstep


def _camera_params(camera: str, t: float, w: int):
    """Return (zoom, shift_x, shift_y) at progress t in [0,1]. Shifts are in pixels."""
    e = _ease(t)
    a = w * 0.028
    if camera == "dolly_in":
        return 0.14 * e, 0, -a * 0.25 * e
    if camera == "dolly_out":
        return 0.14 * (1 - e), 0, 0
    if camera == "pan_left":
        return 0.04, a * (1 - 2 * e), 0
    if camera == "pan_right":
        return 0.04, -a * (1 - 2 * e), 0
    if camera == "rise":
        return 0.05 + 0.04 * e, 0, a * 0.8 * (1 - 2 * e)
    if camera == "orbit":
        ang = math.pi * (e - 0.5)
        return 0.06, a * 1.2 * math.sin(ang), a * 0.3 * (1 - math.cos(ang))
    # float: gentle 3D "breathing" loop
    ang = 2 * math.pi * t
    return 0.05 + 0.02 * math.sin(ang), a * 0.45 * math.sin(ang), a * 0.25 * math.cos(ang)


def render_still(image: Path, out: Path, width: int, height: int, duration: float,
                 fps: int, camera: str | None = None, use_depth: bool = True) -> str:
    """Render `duration` seconds of camera motion over `image` to `out` (mp4).
    Returns the camera preset used."""
    camera = camera or random.choice(CAMERAS)
    bgr = cv2.imread(str(image), cv2.IMREAD_COLOR)
    if bgr is None:
        raise RuntimeError(f"Cannot read image {image}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    sw, sh = round(width * OVERSCAN), round(height * OVERSCAN)
    src = _cover(rgb, sw, sh)

    depth = None
    if use_depth and depth_available():
        try:
            depth = cv2.resize(estimate_depth(src), (width, height), interpolation=cv2.INTER_LINEAR)
            depth = prepare_depth(depth, _max_displacement(camera, width, height))
        except Exception as e:  # noqa: BLE001
            log.warning("depth estimation failed, using Ken Burns: %s", e)

    # Output pixel grid relative to the centre
    xs = np.arange(width, dtype=np.float32) - width / 2
    ys = np.arange(height, dtype=np.float32) - height / 2
    gx, gy = np.meshgrid(xs, ys)
    scx, scy = sw / 2, sh / 2
    base = 1.0  # output pixels map 1:1 into the overscanned source at zoom 0
    if depth is not None:
        near = depth - 0.5             # -0.5 (far) .. +0.5 (near), focus plane in the middle
        zoom_weight = (1 - ZOOM_NEAR_GAIN) + ZOOM_NEAR_GAIN * depth  # near pixels zoom more
    n = max(1, math.ceil(duration * fps))

    proc = ffmpeg.open_writer(out, width, height, fps)
    try:
        for i in range(n):
            t = i / max(1, n - 1)
            z, dx, dy = _camera_params(camera, t, width)
            if depth is None:
                scale = base + z
                mx = scx + gx / scale - dx * 0.6
                my = scy + gy / scale - dy * 0.6
            else:
                scale = base + z * zoom_weight
                mx = scx + gx / scale - dx * near * SHIFT_GAIN
                my = scy + gy / scale - dy * near * SHIFT_GAIN
            frame = cv2.remap(src, mx.astype(np.float32), my.astype(np.float32),
                              interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise ffmpeg.FFmpegError(proc.stderr.read().decode(errors="replace")[-1500:])
    finally:
        if proc.poll() is None:
            proc.kill()
    return camera + ("" if depth is not None else " (ken burns)")


def prepare_video(src: Path, out: Path, width: int, height: int, duration: float, fps: int) -> None:
    """Fit a stock clip to the frame (cover + centre crop), loop if short, drop its audio."""
    ffmpeg.run([
        "-stream_loop", "-1", "-i", str(src), "-t", f"{duration:.3f}",
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,"
               f"crop={width}:{height},fps={fps},setsar=1,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", str(out),
    ])
