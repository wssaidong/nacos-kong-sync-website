"""Minimal deterministic text shaping for film-src.

Works around a skia-python Font.getPaths behavior that skips glyphs without
outlines (spaces), which desynchronizes per-glyph paths from harfbuzz positions.
Pairs each harfbuzz glyph position with skia Font.getPath (always one to one).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import skia as sk
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=8)
def _face(file: str, axes_key: tuple):
    blob = hb.Blob.from_file_path(file)
    face = hb.Face(blob)
    font = hb.Font(face)
    axes = dict(axes_key)
    if axes:
        font.set_variations(axes)
    tf = sk.Typeface.MakeFromFile(file)
    if axes:
        vp = sk.FontArguments.VariationPosition
        coords = vp.Coordinates(
            [vp.Coordinate(int.from_bytes(k.encode("ascii"), "big"), v) for k, v in sorted(axes.items())]
        )
        tf2 = tf.makeClone(sk.FontArguments().setVariationDesignPosition(vp(coords)))
        if not tf2:
            raise ValueError(f"could not load typeface {file} axes={axes}")
        tf = tf2
    return face, font, tf, face.upem


def _positions(file, axes_key, text, features):
    _, font, _, _ = _face(file, axes_key)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, dict(features))
    return [
        (i.codepoint, i.cluster, p.x_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


@dataclass
class Shaped:
    """A shaped single line in pixel space; baseline y=0, pen origin x=0."""

    file: str
    axes: tuple
    text: str
    size: float
    em: float
    glyphs: list
    path: sk.Path
    width: float
    ink: tuple


def shape_text(file, text, size, axes=None, features=None, tracking=0.0):
    """Shape one visible line. Returns Shaped (path at baseline origin)."""
    if not text or text.splitlines() != [text]:
        raise ValueError("shape one visible line at a time")
    axes = dict(axes or {})
    axes_key = tuple(sorted(axes.items()))
    feats = tuple(sorted((features or {}).items()))
    upem, glyphs, paths = _pixel_outlines(file, axes_key, text, feats, size)
    sc = size / upem
    run = sk.Path()
    x = 0.0
    prev = None
    for gid, cluster, adv, xo, yo in glyphs:
        if prev is not None and cluster != prev:
            x += tracking * size
        p = paths[gid]
        if p is not None and not p.isEmpty():
            run.addPath(p, (x + xo) * sc, -yo * sc)
        x += adv
        prev = cluster
    if run.isEmpty():
        raise ValueError(f"no outlines for {text!r}")
    b = run.computeTightBounds()
    ink = (b.left(), b.top(), b.right(), b.bottom())
    return Shaped(file, axes_key, text, size, upem, glyphs, run, x * sc, ink)


@lru_cache(maxsize=64)
def _pixel_outlines(file, axes_key, text, feats, size):
    _, _, tf, upem = _face(file, axes_key)
    glyphs = _positions(file, axes_key, text, feats)
    sfont = sk.Font(tf, size)
    paths = {}
    for gid in {g[0] for g in glyphs}:
        p = sfont.getPath(gid)
        if p is not None and not p.isEmpty():
            paths[gid] = p
        else:
            paths[gid] = None
    return upem, glyphs, paths


def place(sh: Shaped, x, y_baseline, align=0.0) -> sk.Path:
    """Return the line path translated so align=0 left / .5 center / 1 right of x."""
    w = sh.ink[2] - sh.ink[0]
    dx = x - (sh.ink[0] + w * align)
    m = sk.Matrix.Translate(dx, y_baseline)
    p = sk.Path(sh.path)
    p.transform(m)
    return p


def ink_centered(sh: Shaped, x, y_baseline, align=0.5):
    """(path, ink) translated by visible-ink centering."""
    w = sh.ink[2] - sh.ink[0]
    dx = x - (sh.ink[0] + w * align)
    p = sk.Path(sh.path)
    p.transform(sk.Matrix.Translate(dx, y_baseline))
    ink = tuple(v + (dx if i % 2 == 0 else y_baseline) for i, v in enumerate(sh.ink))
    return p, (ink[0], ink[1], ink[2], ink[3])
