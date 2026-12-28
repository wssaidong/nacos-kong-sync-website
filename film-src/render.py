"""Render entry for the nacos-kong-sync launch film.

Usage (film-src/.venv/bin/python render.py <command>):
  still <frame> <png>          one exposed still
  preview <start> [stop]       render a range (stop exclusive) at master settings
  master                       full picture render + finish (music, foley, loudness)
  deliver                      build web deliverables from work/master.mp4
"""
from __future__ import annotations

import subprocess as sp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
SKILL = ROOT.parent / ".agents" / "skills" / "cinetic-studio" / "scripts"
sys.path.insert(0, str(SKILL))

import scene
from scene import W, H, FPS, DUR

OUT = ROOT / "work"
OUT.mkdir(exist_ok=True)
CUTS = [scene.CUT1, scene.CUT2, scene.CUT3, scene.CUT4, scene.CUT5]


def samples_for(t):
    if 13.7 < t < 21.7:
        return 3
    return 2


def still(n, path):
    import skia as sk
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    if n < scene.CUT1:
        scene.act1(c, n)
    elif n < scene.CUT2:
        scene.act2a(c, n)
    elif n < scene.CUT3:
        scene.act2b(c, n)
    elif n < scene.CUT4:
        scene.act3a(c, n)
    elif n < scene.CUT5:
        scene.act3b(c, n)
    else:
        scene.act4(c, n)
    surface.makeImageSnapshot().save(str(path))


def preview(start, stop):
    import stage as st
    st.render(scene.scene, OUT / "preview.mp4", DUR, fps=FPS,
              samples=samples_for, shutter=0.42, crf=15,
              start=start, stop=stop, cuts=CUTS, threads=4)


def cues():
    import stage as st
    A = str(ROOT / "audio")
    def cue(file, frame, hit, dur, db, action):
        return st.Cue(f"{A}/{file}", frame, hit, 0, dur, db, action)
    return [
        cue("kenney/tick_001.ogg", 439, 4, 0.05, -15, "cut to terminal"),
        cue("kenney/tick_001.ogg", 470, 4, 0.05, -14, "typing starts"),
        cue("kenney/toggle_001.ogg", 586, 6, 0.14, -13, "command complete"),
        cue("kenney/tick_002.ogg", 600, 4, 0.03, -18, "log line"),
        cue("kenney/tick_002.ogg", 630, 4, 0.03, -18, "log line"),
        cue("kenney/switch_002.ogg", 727, 30, 0.5, -14, "dock and build"),
        cue("kenney/tick_001.ogg", 830, 4, 0.05, -16, "flow starts"),
        cue("kenney/confirmation_001.ogg", 880, 5, 0.3, -15, "instance appears"),
        cue("kenney/confirmation_001.ogg", 900, 5, 0.3, -18, "target added"),
        cue("kenney/drop_003.ogg", 1050, 5, 0.2, -13, "instance deregisters"),
        cue("kenney/toggle_001.ogg", 1070, 6, 0.14, -16, "drain starts"),
        cue("kenney/confirmation_002.ogg", 1180, 5, 0.54, -15, "instance returns"),
        cue("kenney/select_001.ogg", 1297, 4, 0.05, -15, "topology cut"),
        cue("kenney/select_001.ogg", 1585, 4, 0.05, -16, "grafana cut"),
        cue("kenney/confirmation_001.ogg", 2020, 5, 0.3, -14, "mark reveal"),
    ]


def ducks():
    return [
        (470, 0.25, 0.55, 5),   # typing
        (727, 0.2, 0.6, 5),     # dock + build
        (2020, 0.25, 0.7, 4),   # mark reveal
    ]


def master():
    import stage as st
    pic = OUT / "picture.mp4"
    for stale in (pic, OUT / "master.mp4", OUT / "cues.json"):
        stale.unlink(missing_ok=True)
    st.render(scene.scene, pic, DUR, fps=FPS, samples=samples_for, shutter=0.42,
              crf=15, cuts=CUTS, threads=4,
              cache=OUT / "parts", chunk=240,
              inputs=[ROOT / "scene.py", ROOT / "typeshape.py", ROOT / "fonts" / "Inter-Variable.ttf",
                      ROOT / "fonts" / "JetBrainsMono.ttf",
                      ROOT.parent / "public" / "images" / "console-topology.png",
                      ROOT.parent / "public" / "images" / "grafana-sync-loop.jpeg"],
              revision="v2")
    st.finish(pic, OUT / "master.mp4", DUR, FPS,
              bed=(ROOT / "audio" / "sb_resonance.mp3", 7.9125), cues=cues(),
              ducks=ducks(), fade=2.2, log=OUT / "cues.json")



def deliver():
    """Build web deliverables from work/master.mp4 into public/film/."""
    import numpy as np
    site = ROOT.parent
    film_dir = site / "public" / "film"
    film_dir.mkdir(exist_ok=True)
    master = OUT / "master.mp4"

    # 1) web mp4: two-pass ~3.0 Mbps video + 96k audio -> under 15 MB
    web = film_dir / "nacos-kong-sync-demo.mp4"
    pl = str(OUT / "ffmpeg2pass")
    sp.run(["ffmpeg", "-y", "-v", "error", "-i", str(master),
            "-c:v", "libx264", "-b:v", "3000k", "-pass", "1",
            "-passlogfile", pl,
            "-profile:v", "high", "-preset", "slow", "-g", "120",
            "-an", "-f", "mp4", "/dev/null"], check=True)
    sp.run(["ffmpeg", "-y", "-v", "error", "-i", str(master),
            "-c:v", "libx264", "-b:v", "3000k", "-pass", "2",
            "-passlogfile", pl,
            "-profile:v", "high", "-preset", "slow", "-g", "120",
            "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
            str(web)], check=True)

    # 2) poster from the flow hero frame
    import stage as st
    px = st.expose(scene.scene, 950, fps=FPS, samples=2)
    pil_save(px, film_dir / "poster.jpg")

    # 3) preview gif: flow hero section
    gif_in = OUT / "gifsrc.mp4"
    sp.run(["ffmpeg", "-y", "-v", "error", "-ss", "13.9", "-t", "3.0", "-i", str(master),
            "-vf", "fps=12,scale=760:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
            "-loop", "0", str(film_dir / "preview.gif")], check=True)

    # 4) subtitles
    write_vtt(film_dir / "demo.vtt")
    print("deliver done")


def pil_save(px, path):
    """Save an RGB uint8 array as JPEG via ffmpeg (no PIL dependency)."""
    import numpy as np
    h, w, _ = px.shape
    raw = np.asarray(px).tobytes()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-i", "-",
           "-frames:v", "1", "-q:v", "2", str(path)]
    sp.run(cmd, input=raw, check=True)


def write_vtt(path):
    lines = [
        ("00:00:00.500", "00:00:02.800", "Your instances just changed."),
        ("00:00:03.200", "00:00:05.500", "Your Kong targets didn't."),
        ("00:00:07.700", "00:00:11.000", "One container keeps them in sync."),
        ("00:00:15.000", "00:00:17.300", "Instances become targets. Live."),
        ("00:00:18.200", "00:00:20.600", "Weights track every change."),
        ("00:00:22.200", "00:00:25.300", "The whole mapping, at a glance."),
        ("00:00:26.900", "00:00:29.800", "Drift turns red. P95 stays in view."),
        ("00:00:31.800", "00:00:34.200", "Stop babysitting Kong targets."),
        ("00:00:34.500", "00:00:38.000", "nacos-kong-sync - github.com/wssaidong/nacos-kong-sync"),
   ]
    out = ["WEBVTT", ""]
    for a, b, s in lines:
        out += [f"{a} --> {b}", s, ""]
    path.write_text("\n".join(out), encoding="utf8")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "still":
        still(int(sys.argv[2]), sys.argv[3])
    elif cmd == "preview":
        preview(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "master":
        master()
    elif cmd == "deliver":
        deliver()
    else:
        raise SystemExit(f"unknown command {cmd!r}")
