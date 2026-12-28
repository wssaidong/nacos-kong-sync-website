# film-src/ — the launch film source project

The 40 s launch film embedded on the site's home page is rebuilt from this
folder. Everything is deterministic code: re-running the render reproduces
the picture byte-for-byte.

## Layout

```
film-src/
  scene.py       scene(t, frame) -> (1080, 1920, 3) uint8 — all six shots
  typeshape.py   minimal harfbuzz + skia text shaping (self-contained)
  render.py      entry: still / preview / master / deliver
  edit.json      the edit map (copy, readable windows, joins)
  copy.md        the film script and beat notes
  edit-plan-review.txt   review.py --plan output snapshot
  fonts/         Inter (OFL) + JetBrains Mono (OFL) — redistributable
  audio/         sb_resonance.mp3 (CC-BY 4.0) + kenney/ (CC0) + CREDITS.md
  work/          renders and scratch (gitignored)
  .venv/         project env (gitignored)
```

## Rebuild

```bash
cd film-src
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt --index-url https://pypi.org/simple

# 10 s sample to verify the chain (writes work/preview.mp4)
.venv/bin/python render.py preview 0 600

# full render + mix -> work/picture.mp4, work/master.mp4
.venv/bin/python render.py master

# web deliverables -> ../public/film/
.venv/bin/python render.py deliver
```

## Notes

- Timeline: 2304 frames @ 60 fps = 38.4 s. Cuts land on a 100 BPM grid from the
  music (beat zero at source second 0.1125, via the skill's rhythm.py).
- `render.py deliver` needs `ffmpeg` on PATH (libx264). The two-pass web encode
  targets ~3.0 Mbps so the mp4 stays under the site's 15 MB budget.
- The skill scripts live at `.agents/skills/cinetic-studio/scripts/` (install
  with `npx skills add Leonxlnx/cinetic --skill cinetic-studio`). scene.py only
  needs `stage.render` / `stage.finish` / `graphic.rgb` from there.
- Known upstream quirk: skia-python's `Font.getPaths` skips glyphs without
  outlines, which desyncs the skill's lettering.py from harfbuzz positions.
  film-src ships its own `typeshape.py` to stay independent of that behavior.
