# Extending

## Add a visual style

Edit `engine/engine/presets/styles.yaml`:

```yaml
watercolor:
  label: "Watercolor"
  prefer: ai            # or stock
  suffix: "soft watercolor painting, paper texture, gentle washes of color"
  negative: "photo, 3d render, text, watermark"
```

Add an emoji for it in `apps/ui/src/components/ui.tsx` (`STYLE_EMOJI`).

## Add a format

`engine/engine/presets/formats.yaml`: width/height, min/max seconds, scene range, caption mode (`word`/`line`), `guidance` text, `long_form: true` for chapters.

## Voices

Edge: any voice from `GET /api/voices`. Kokoro: voice IDs such as `af_heart`, `am_michael`, `bf_emma` (see the kokoro-onnx voices list).

## Music

Drop files in `<data>/music/` with a mood word in the name or folder (`upbeat`, `calm`, `epic`, `mysterious`, `inspiring`, `dark`, `playful`, `emotional`). Bundled tracks go in `engine/engine/assets/music/` (only redistributable licenses).

## Camera moves

`engine/engine/pipeline/visuals/motion.py`: add a branch to `_camera_params()` returning `(zoom, shift_x, shift_y)` for progress `t`, and add the name to `CAMERAS`. Depth smoothing adapts automatically via `_max_displacement()`.
