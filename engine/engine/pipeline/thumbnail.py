"""Thumbnail: best scene image + big outlined title text."""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .. import ffmpeg
from ..config import FONTS_DIR
from .schema import Project


def make_thumbnail(project: Project, out: Path, vertical: bool) -> Path:
    w, h = (1080, 1920) if vertical else (1280, 720)
    src = _source_image(project, out.parent)
    img = Image.open(src).convert("RGB")
    m = 0.06  # trim edges like the video's overscan (also removes provider watermarks)
    img = img.crop((int(img.width * m), int(img.height * m), int(img.width * (1 - m)), int(img.height * (1 - m))))
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x0, y0 = (img.width - w) // 2, (img.height - h) // 2
    img = img.crop((x0, y0, x0 + w, y0 + h))

    # darken the text area with a soft gradient so the title is readable
    overlay = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(overlay)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=int(170 * max(0, (y / h - 0.35) / 0.65)))
    img = Image.composite(Image.new("RGB", (w, h), "black"), img, overlay.filter(ImageFilter.GaussianBlur(8)))

    draw = ImageDraw.Draw(img)
    title = project.title.upper()
    size = int(w * (0.11 if vertical else 0.085))
    from .. import languages

    face = languages.font_file(project.description_language or project.language)
    font = ImageFont.truetype(str(FONTS_DIR / face), size)
    lines = textwrap.wrap(title, width=14 if vertical else 20)[:4]
    line_h = int(size * 1.12)
    y = h - int(h * 0.08) - line_h * len(lines)
    for i, line in enumerate(lines):
        tw = draw.textlength(line, font=font)
        fill = "#FFE500" if i == 0 else "white"
        draw.text(((w - tw) / 2, y + i * line_h), line, font=font, fill=fill,
                  stroke_width=max(4, size // 14), stroke_fill="black")
    img.save(out, quality=92)
    return out


def _interest(path: Path) -> float:
    """How 'thumbnail-worthy' an image is: a clear foreground subject (depth contrast from the
    local depth model) with detail and colour. Empty backgrounds score low."""
    import cv2
    import numpy as np

    from .visuals import motion

    img = cv2.imread(str(path))
    if img is None:
        return -1
    img = cv2.resize(img, (256, int(256 * img.shape[0] / img.shape[1])))
    detail = cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 1].mean()
    score = float(np.log1p(detail) * (sat + 20))
    if motion.depth_available():
        try:
            d = motion.estimate_depth(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            near = float((d > 0.6).mean())  # share of the frame that is "subject"
            subject = d.std() * (1.0 if 0.08 < near < 0.7 else 0.4)
            score *= 0.3 + 3 * subject
        except Exception:  # noqa: BLE001
            pass
    return score


def _source_image(project: Project, work: Path) -> Path:
    stills = list(dict.fromkeys(Path(s.visual_path) for s in project.scenes
                                if s.visual_path and not s.visual_is_video
                                and "placeholder_" not in s.visual_path))
    if stills:
        return max(stills[:12], key=_interest)
    for s in project.scenes:
        if s.visual_path:
            frame = work / "thumb_src.jpg"
            ffmpeg.run(["-ss", "1", "-i", s.visual_path, "-frames:v", "1", str(frame)])
            return frame
    raise RuntimeError("No visuals to build a thumbnail from")
