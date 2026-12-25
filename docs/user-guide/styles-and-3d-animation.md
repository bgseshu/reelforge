# Styles and 3D animation

| Look | What you get | Pictures come from |
|---|---|---|
| 🧸 **3D animated** | Cute, Pixar-like 3D movie stills | Free AI images |
| 🌸 **Anime** | Japanese animation style | Free AI images |
| 🎨 **2D cartoon** | Flat, bright cartoon | Free AI images |
| 🧱 **Claymation** | Plasticine stop-motion look | Free AI images |
| 🎬 **Cinematic** | Dramatic film stills | Free AI images |
| 📷 **Realistic** | Real stock video clips | Pexels / Pixabay (needs a free key) |

All scenes in one video share the same style, so the video looks consistent.

## How pictures move (the "3D effect")

Still pictures are turned into moving shots with a **3D camera effect**:

1. A small AI model (*Depth-Anything*, free and open-source) works out how far away each part of the picture is.
2. A virtual camera then moves through the scene. Things in front move more than things behind, like real 3D.

![Three moments of one 3D camera move](../assets/screens/parallax-frames.png)

Camera moves used (they rotate automatically between scenes): **dolly in**, **dolly out**, **pan left/right**, **orbit**, **rise**, **float**.

!!! info "Free and unlimited"
    The 3D effect runs on your own computer (or your server). There are no fees, accounts or limits. It takes about 1–3 seconds per scene.

!!! note "What it can't do"
    The camera moves *through* a picture. Characters don't walk or talk. Truly animated AI video isn't reliably available for free yet.
