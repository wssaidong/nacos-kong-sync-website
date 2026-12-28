"""nacos-kong-sync launch film - scene definition (Cinetic Studio workflow).

scene(t, frame) returns (1080, 1920, 3) uint8 RGB. Everything is a pure
function of (t, frame): particles, typing, counters and transitions.
Timeline: 2304 frames @ 60 fps = 38.4 s, cut on a 100 BPM beat grid.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import skia as sk

sys.path.insert(0, str(Path(__file__).resolve().parent))
import typeshape as ts

W, H, FPS = 1920, 1080, 60
DUR = 38.4

FONT = str(ts.ROOT / "fonts" / "Inter-Variable.ttf")
MONO = str(ts.ROOT / "fonts" / "JetBrainsMono.ttf")

# palette
BG0 = (0x0B, 0x0F, 0x16)
BG1 = (0x10, 0x17, 0x24)
PANEL = (0x11, 0x19, 0x28)
STROKE = (0x22, 0x30, 0x46)
INK = (0xEA, 0xF2, 0xFB)
DIM = (0x8F, 0x9D, 0xB0)
FAINT = (0x5A, 0x66, 0x78)
GREEN = (0x35, 0xC8, 0x7C)
BLUE = (0x3B, 0x9E, 0xFF)
AMBER = (0xF5, 0xB8, 0x3C)
RED = (0xF3, 0x5A, 0x5A)


def C(rgb, a=1.0):
    r, g, b = rgb
    return sk.Color4f(r / 255, g / 255, b / 255, a)


def CI(rgb, a=1.0):
    r, g, b = rgb
    return sk.ColorSetARGB(int(round(a * 255)), r, g, b)


# beat grid: 100 BPM from source second 0.1125 (rhythm.py)
def bt(n):
    return round(6.75 + 36 * n)


CUT1, CUT2, CUT3, CUT4, CUT5, END = bt(12), bt(20), bt(36), bt(44), bt(52), 2304
COPY_Y = 218  # the film's single copy plane


def clamp01(v):
    return 0.0 if v < 0 else 1.0 if v > 1 else v


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * clamp01(t)


# ---------- cached static layers ----------
_bg = None


def _build_bg():
    global _bg
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    paint = sk.Paint()
    paint.setColor4f(C(BG0), None)
    c.drawPaint(paint)
    grad = sk.GradientShader.MakeLinear(
        [sk.Point(0, 0), sk.Point(0, H)],
        [CI(BG0), CI((0x0D, 0x14, 0x20))],
        None, sk.TileMode.kClamp,
    )
    p2 = sk.Paint(Shader=grad)
    c.drawPaint(p2)
    # dot grid
    pgrid = sk.Paint(Color4f=C(INK, 0.045))
    for gy in range(30, H, 48):
        for gx in range(30, W, 48):
            c.drawCircle(gx, gy, 1.1, pgrid)
    # vignette
    vign = sk.Paint(
        Shader=sk.GradientShader.MakeRadial(
            sk.Point(W / 2, H / 2), 1150,
            [CI((0, 0, 0), 0.0), CI((0, 0, 0), 0.42)],
            None, sk.TileMode.kClamp,
        )
    )
    c.drawPaint(vign)
    _bg = surf.makeImageSnapshot()
    return _bg


def draw_bg(c):
    c.drawImage(_bg or _build_bg(), 0, 0)


# ---------- text helpers ----------
_cache = {}


def T(text, size, mono=False, wght=430):
    key = (text, size, mono, wght)
    sh = _cache.get(key)
    if sh is None:
        file = MONO if mono else FONT
        axes = {"wght": wght} if not mono else {"wght": wght}
        sh = ts.shape_text(file, text, size, axes=axes)
        _cache[key] = sh
    return sh


def text(c, s, x, y, size=30, color=INK, mono=False, wght=430, align=0.5, alpha=1.0):
    if not s.strip() or alpha <= 0:
        return
    paint = sk.Paint(Color4f=C(color, alpha), AntiAlias=True)
    p = ts.place(T(s, size, mono, wght), x, y, align)
    c.drawPath(p, paint)


def glow_text(c, s, x, y, size=30, color=INK, mono=False, wght=430, align=0.5, alpha=1.0, glow=14):
    p = ts.place(T(s, size, mono, wght), x, y, align)
    for rad, a in ((glow, 0.35 * alpha), (glow * 2.2, 0.16 * alpha)):
        gp = sk.Paint(Color4f=C(color, a), AntiAlias=True, MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, rad))
        c.drawPath(p, gp)
    c.drawPath(p, sk.Paint(Color4f=C(color, alpha), AntiAlias=True))


# ---------- shape helpers ----------
def panel(c, x0, y0, x1, y1, r=18, fill=PANEL, stroke=STROKE, stroke_a=1.0, fill_a=1.0):
    rr = sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(x0, y0, x1, y1), r, r)
    if fill_a > 0:
        c.drawRRect(rr, sk.Paint(Color4f=C(fill, 0.88 * fill_a)))
    if stroke_a > 0:
        c.drawRRect(rr, sk.Paint(Color4f=C(stroke, stroke_a), Style=sk.Paint.kStroke_Style, StrokeWidth=1.4))


def dot(c, x, y, r, color, alpha=1.0, glow=0.0):
    if glow > 0:
        c.drawCircle(x, y, r + glow, sk.Paint(Color4f=C(color, 0.28 * alpha), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, glow)))
    c.drawCircle(x, y, r, sk.Paint(Color4f=C(color, alpha)))


def ring(c, x, y, r, color, alpha=1.0, width=2.0):
    c.drawCircle(x, y, r, sk.Paint(Color4f=C(color, alpha), Style=sk.Paint.kStroke_Style, StrokeWidth=width))


def chip(c, s, x, y, size=20, mono=True, fg=INK, bg=None, border=None, align=0.0, alpha=1.0):
    """Small pill label; x is left or center per align. Returns width."""
    sh = T(s, size, mono=mono)
    wpx = sh.ink[2] - sh.ink[0]
    pad = size * 0.55
    tw = wpx + pad * 2
    if align == 0.5:
        left = x - tw / 2
    elif align == 1.0:
        left = x - tw
    else:
        left = x
    top = y - size * 0.85
    if bg is not None or border is not None:
        rr = sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(left, top, left + tw, y + size * 0.42), size * 0.5, size * 0.5)
        if bg is not None:
            c.drawRRect(rr, sk.Paint(Color4f=C(bg, 0.16 * alpha)))
        if border is not None:
            c.drawRRect(rr, sk.Paint(Color4f=C(border, 0.75 * alpha), Style=sk.Paint.kStroke_Style, StrokeWidth=1.3))
    text(c, s, left + pad, y, size, fg, mono=mono, align=0.0, alpha=alpha)
    return tw


def vline(c, x0, y0, x1, y1, color, alpha=1.0, width=1.6, dash=False):
    p = sk.Paint(Color4f=C(color, alpha), StrokeWidth=width)
    if dash:
        p.setPathEffect(sk.DashPathEffect.Make([6, 7], 0))
    c.drawLine(x0, y0, x1, y1, p)


def reveal(path, t, canvas, paint, from_left=True):
    """Left-to-right stroke reveal of a path's draw-on, t in 0..1."""
    m = sk.PathMeasure(path, False)
    length = m.getLength()
    if t <= 0:
        return
    seg = sk.Path()
    if t >= 1:
        canvas.drawPath(path, paint)
        return
    if not m.getSegment(0, length * t, seg, True):
        return
    canvas.drawPath(seg, paint)


# ---------- copy lines ----------
COPY_LINES = [
    ("Your instances just changed.", 30, 170),
    ("Your Kong targets didn't.", 190, 330),
    ("One container keeps them in sync.", 462, 660),
    ("Instances become targets. Live.", 900, 1040),
    ("Weights track every change.", 1090, 1236),
    ("The whole mapping, at a glance.", 1330, 1520),
    ("Drift turns red. P95 stays in view.", 1615, 1790),
    ("Stop babysitting Kong targets.", 1910, 2050),
]


def copy_alpha(n, first, until):
    """Fade in 12f before first, out 10f after until."""
    a = 1.0
    if n < first - 12:
        return 0.0
    if n < first:
        a = (n - (first - 12)) / 12
    if n > until:
        a *= max(0.0, 1 - (n - until) / 10)
    return clamp01(a)


def draw_copy(c, n):
    y = COPY_Y
    for s, first, until in COPY_LINES:
        a = copy_alpha(n, first, until)
        if a <= 0:
            continue
        rise = (1 - ease_out(clamp01((n - (first - 12)) / 12))) * 14
        text(c, s, W / 2, y + rise, size=44, color=INK, wght=520, alpha=a)


# ---------- ACT 1: pain (0 .. CUT1) ----------
TARGETS = ["10.0.1.12:8080", "10.0.1.13:8080", "10.0.1.14:8080"]
TGT_W = [100, 100, 100]


def row(c, x0, y, x1, s_ip, w, state, appear, ip_color, w_color):
    """One instance/target row. state: 'on' | 'dim' | 'drain'."""
    a = ease_out(appear)
    if a <= 0:
        return
    dy = (1 - a) * 14
    aa = 0.25 + 0.75 * a
    dot(c, x0 + 20, y + dy, 7, ip_color, alpha=aa * (0.25 if state == "dim" else 1.0),
        glow=0 if state == "dim" else 5)
    ipa = aa * (0.3 if state == "dim" else 1.0)
    text(c, s_ip, x0 + 44, y + dy, size=26, color=INK, mono=True, align=0.0, alpha=ipa)
    if w is not None:
        text(c, f"w {w}", x1 - 26, y + dy, size=24, color=w_color, mono=True, align=1.0,
             alpha=ipa if state != "drain" else aa)


def act1(c, n):
    draw_bg(c)
    draw_copy(c, n)
    t_in = ease_out(clamp01(n / 14))
    base = (1 - t_in) * 16
    # left panel: Kong upstream / targets
    lx0, ly0, lx1, ly1 = 250, 340 + base, 930, 780 + base
    slideL = (1 - ease_out(clamp01((n - 4) / 14))) * -40
    panel(c, lx0 + slideL, ly0, lx1 + slideL, ly1, fill=PANEL)
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(lx0, ly0 - 4, lx1, ly1 + 4))
    c.translate(slideL, 0)
    text(c, "KONG UPSTREAM · demo-svc", 250 + 34, ly0 + 52, size=25, color=DIM, mono=True, wght=460, align=0.0)
    chip(c, "LAST WRITE 09:41", 250 + 34, ly0 + 92, size=17, fg=DIM, border=STROKE)
    for i, (ip, w) in enumerate(zip(TARGETS, TGT_W)):
        row(c, 250, 480 + i * 64 + base, 930, ip, w, "on",
            clamp01((n - 12 - i * 6) / 10), BLUE, DIM)
    # red X marks at 316/344 on rows 1,2 (13,14)
    for k, xf in ((1, 316), (2, 344)):
        if n < xf:
            continue
        p = ease_out(clamp01((n - xf) / 10))
        y = 480 + k * 64 + base
        cx, cy = 700, y
        for dx in (-1, 1):
            vline(c, cx - 11 * p * dx, cy - 11 * p * dx, cx + 11 * p * dx, cy + 11 * p * dx, RED, alpha=0.9 * p, width=3.2)
        vline(c, 470, y, 930, y, RED, alpha=0.28 * p, width=1.4, dash=True)
    if n >= 360:
        p = ease_out(clamp01((n - 360) / 12))
        chip(c, "STALE", 930 - 118, ly0 + 52, size=19, fg=RED, border=RED, align=0.0,
             alpha=p)
    c.restore()
    # right panel: live service instances
    rx0, ry0, rx1, ry1 = 990, 340 + base, 1670, 780 + base
    slideR = (1 - ease_out(clamp01((n - 10) / 14))) * 40
    panel(c, rx0 + slideR, ry0, rx1 + slideR, ry1, fill=PANEL)
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(rx0, ry0 - 4, rx1, ry1 + 4))
    c.translate(slideR, 0)
    dot(c, 990 + 36, ry0 + 52, 6, GREEN, glow=5)
    text(c, "SERVICE · demo-svc", 990 + 56, ry0 + 52, size=25, color=DIM, mono=True, wght=460, align=0.0)
    chip(c, "LIVE", 1670 - 34, ry0 + 52, size=17, fg=GREEN, border=GREEN, align=1.0)
    lives = [0, 1, 2]
    for i, ip in enumerate(TARGETS):
        y = 480 + i * 64 + base
        state = "on"
        if i == 1 and n >= 156:
            state = "dim"
        if i == 2 and n >= 216:
            state = "dim"
        row(c, 990, y, 1670, ip, None, state, clamp01((n - 12 - i * 6) / 10), GREEN, DIM)
    # 4th instance appears at 84
    if n >= 84:
        p = ease_out(clamp01((n - 84) / 12))
        y = 480 + 3 * 64 + base
        row(c, 990, y, 1670, "10.0.1.15:8080", None, "on", p, GREEN, DIM)
        if n < 84 + 40:
            ring(c, 990 + 20, y, 10 + 22 * (1 - p) + 8 * p, GREEN, alpha=0.7 * (1 - p))
    c.restore()
    # connector lines target row <-> instance row
    for i in range(3):
        y = 480 + i * 64 + base
        broken = (i == 1 and n >= 316) or (i == 2 and n >= 344)
        col = RED if broken else FAINT
        dash = not broken
        vline(c, 930, y, 990, y, col, alpha=0.5, width=1.4, dash=dash)
    y3 = 480 + 3 * 64 + base
    if n >= 84:
        p = ease_out(clamp01((n - 96) / 10))
        # no target exists for the new instance: dashed red hint line toward target panel
        vline(c, 930, y3, 990, y3, RED, alpha=0.0)
    # headline copy handled by draw_copy


# ---------- ACT 2a: terminal (CUT1 .. CUT2) ----------
DOCKER_CMD = [
    "docker run --rm -p 8080:8080 \\",
    "  -e NKS_API_KEY=dev-key \\",
    "  -e NKS_DATA_DIR=/data -v nks-data:/data \\",
    "  ghcr.io/wssaidong/nacos-kong-sync:0.8.0",
]
CMD_TEXT = " ".join(DOCKER_CMD)
TYPE_START, TYPE_END = 470, 586
CMD_SHORT = "$ docker run ... nacos-kong-sync:0.8.0"


def terminal_geom(n):
    """Terminal rect across the terminal shot and the lift to the top bar."""
    if n < CUT2 - 37:
        return 420, 330, 1500, 750
    t = smooth(clamp01((n - (CUT2 - 37)) / 37))
    cx = 960
    cy = mix(540, 118, t)
    h = mix(420, 56, t)
    wbar = mix(1080, 1180, t)
    return cx - wbar / 2, cy - h / 2, cx + wbar / 2, cy + h / 2


def typed_len(n):
    total = len(CMD_TEXT)
    return int(total * clamp01((n - TYPE_START) / (TYPE_END - TYPE_START)) ** 0.85)


def act2a(c, n):
    draw_bg(c)
    draw_copy(c, n)
    x0, y0, x1, y1 = terminal_geom(n)
    appear = ease_out(clamp01((n - CUT1 - 2) / 12))
    if appear <= 0:
        return
    lifting = n >= CUT2 - 37
    # content fades out during the lift; the docked bar gets a one-line command
    ta = 1.0
    if lifting:
        ta = 1 - smooth(clamp01((n - (CUT2 - 37)) / 16))
    c.save()
    c.translate(0, (1 - appear) * 20)
    c.saveLayer(sk.Rect.MakeLTRB(0, 0, W, H), sk.Paint(Alphaf=appear))
    panel(c, x0, y0, x1, y1, r=14, fill=(0x0D, 0x13, 0x1D), stroke=STROKE, stroke_a=0.9, fill_a=1.0)
    if not lifting:
        for i, col in enumerate(((0xFF, 0x6B, 0x5A), (0xF5, 0xB8, 0x3C), (0x35, 0xC8, 0x7C))):
            c.drawCircle(x0 + 30 + i * 24, y0 + 26, 6, sk.Paint(Color4f=C(col, 0.55)))
        text(c, "sh", (x0 + x1) / 2, y0 + 32, size=18, color=FAINT, mono=True)
        vline(c, x0, y0 + 52, x1, y0 + 52, STROKE, alpha=0.7)
        rem = typed_len(n)
        ty = y0 + 96
        cx_pos = x0 + 76
        cy_pos = ty
        vis_last = ""
        for i, ln in enumerate(DOCKER_CMD):
            if rem <= 0:
                break
            vis = ln[:rem]
            rem -= len(ln)
            if i == 0:
                text(c, "$", x0 + 40, ty, size=27, color=GREEN, mono=True, align=0.0, alpha=ta)
            text(c, vis, x0 + 76, ty, size=27, color=INK, mono=True, align=0.0, alpha=ta)
            cx_pos = x0 + 76 + T(vis, 27, mono=True).width if vis.strip() else cx_pos
            cy_pos, vis_last = ty, vis
            ty += 44
        if n % 60 < 36:
            c.drawRect(sk.Rect.MakeLTRB(cx_pos + 8, cy_pos - 20, cx_pos + 14, cy_pos + 6),
                       sk.Paint(Color4f=C(GREEN, 0.9)))
        if n >= 600:
            a1 = ease_out(clamp01((n - 600) / 10))
            text(c, "connected to kong admin", x0 + 100, ty + 10, size=22, color=DIM, mono=True, align=0.0, alpha=a1 * ta)
            dot(c, x0 + 84, ty + 3, 4, GREEN, alpha=a1 * ta)
        if n >= 630:
            a2 = ease_out(clamp01((n - 630) / 10))
            text(c, "watching nacos - demo-svc live", x0 + 100, ty + 46, size=22, color=DIM, mono=True, align=0.0, alpha=a2 * ta)
            dot(c, x0 + 84, ty + 39, 4, GREEN, alpha=a2 * ta)
    else:
        a = ease_out(clamp01((n - (CUT2 - 30)) / 12))
        text(c, CMD_SHORT, 960, y1 - 16, size=24, color=DIM, mono=True, wght=430, alpha=a)
    c.restore()
    c.restore()


# ---------- ACT 2b: data flow (CUT2 .. CUT3) ----------
NAS = ["10.0.4.12:8080", "10.0.4.13:8080", "10.0.4.14:8080", "10.0.4.19:8080"]
PX0, PX1, PY = 786, 1134, 566


def nacos_state(n):
    """Instance visibility: (12,13,14) visible from start, 19 appears 880, 13 leaves 1050, returns 1180."""
    vis = {}
    for i in range(3):
        vis[i] = True
    vis[3] = n >= 880
    if n >= 1050:
        vis[1] = False
    if n >= 1180:
        vis[1] = True
    return vis


def act2b(c, n):
    draw_bg(c)
    draw_copy(c, n)
    # docked command bar carries over
    bar_a = ease_out(clamp01((n - CUT2 + 6) / 14))
    x0, y0, x1, y1 = terminal_geom(CUT2 - 1)
    panel(c, x0, y0, x1, y1, r=28, fill=(0x0D, 0x13, 0x1D), stroke=STROKE, stroke_a=0.8 * bar_a)
    text(c, CMD_SHORT, 960, 128, size=24, color=DIM, mono=True, alpha=bar_a)
    build = ease_out(clamp01((n - CUT2) / 26))
    # Nacos panel (left)
    nx0, ny0, nx1, ny1 = 220, 300, 800, 710
    slide = (1 - ease_out(clamp01((n - CUT2 - 4) / 22))) * -60
    panel(c, nx0 + slide, ny0, nx1 + slide, ny1)
    c.save(); c.clipRect(sk.Rect.MakeLTRB(nx0, ny0 - 6, nx1, ny1 + 6)); c.translate(slide, 0)
    dot(c, nx0 + 36, ny0 + 50, 6, GREEN, glow=5)
    text(c, "NACOS", nx0 + 56, ny0 + 50, size=26, color=INK, wght=540, align=0.0)
    text(c, "nacos.public", nx1 - 36, ny0 + 50, size=20, color=FAINT, mono=True, align=1.0)
    text(c, "service  demo-svc", nx0 + 36, ny0 + 96, size=21, color=DIM, mono=True, align=0.0)
    vis = nacos_state(n)
    rows = []
    for i, ip in enumerate(NAS):
        p = ease_out(clamp01((n - (760 + i * 18)) / 12)) if i < 3 else ease_out(clamp01((n - 880) / 14))
        rows.append((i, ip, p))
    for i, ip, p in rows:
        y = ny0 + 150 + i * 62
        if p <= 0:
            continue
        dy = (1 - p) * 12
        gone = i == 1 and 1050 <= n < 1180
        col = GREEN
        a = p
        if gone:
            a = max(0.0, 1 - (n - 1050) / 16) if n < 1180 else ease_out(clamp01((n - 1180) / 12))
        dot(c, nx0 + 52, y + dy, 7, col, alpha=a, glow=5 if not gone else 0)
        text(c, ip, nx0 + 78, y + dy, size=24, color=INK, mono=True, align=0.0, alpha=a * (0.35 if gone else 1.0))
        if i == 3:
            text(c, "new", nx1 - 40, y + dy, size=18, color=GREEN, mono=True, align=1.0, alpha=a)
        if i == 1 and gone:
            text(c, "deregistered", nx1 - 40, y + dy, size=18, color=RED, mono=True, align=1.0, alpha=a)
        if i == 3 and n < 1050 and n >= 880 and n < 940:
            ring(c, nx0 + 52, y, 10 + 26 * (1 - ease_out(clamp01((n - 880) / 30))), GREEN, alpha=0.6 * (1 - clamp01((n - 880) / 30)))
    c.restore()
    # Kong panel (right)
    kx0, ky0, kx1, ky1 = 1120, 300, 1700, 710
    slide = (1 - ease_out(clamp01((n - CUT2 - 12) / 22))) * 60
    panel(c, kx0 + slide, ky0, kx1 + slide, ky1)
    c.save(); c.clipRect(sk.Rect.MakeLTRB(kx0, ky0 - 6, kx1, ky1 + 6)); c.translate(slide, 0)
    dot(c, kx0 + 36, ky0 + 50, 6, BLUE, glow=5)
    text(c, "KONG", kx0 + 56, ky0 + 50, size=26, color=INK, wght=540, align=0.0)
    text(c, "upstream demo-svc", kx1 - 36, ky0 + 50, size=20, color=FAINT, mono=True, align=1.0)
    text(c, "targets", kx0 + 36, ky0 + 96, size=21, color=DIM, mono=True, align=0.0)
    pass
    for i, ip in enumerate(NAS):
        if i == 3:
            p = ease_out(clamp01((n - 900) / 14))
        elif i == 1:
            p = ease_out(clamp01((n - (796 + i * 18)) / 12))
        else:
            p = ease_out(clamp01((n - (796 + i * 18)) / 12))
        y = ky0 + 150 + i * 62
        if p <= 0:
            continue
        dy = (1 - p) * 12
        w, wcol = target_weights(i, n)
        exiting = i == 1 and 1130 <= n < 1180
        a = p
        if exiting:
            a = max(0.0, 1 - (n - 1130) / 14)
        dot(c, kx0 + 52, y + dy, 7, wcol, alpha=a)
        text(c, ip, kx0 + 78, y + dy, size=24, color=INK, mono=True, align=0.0, alpha=a)
        text(c, f"w {w}", kx1 - 40, y + dy, size=24, color=wcol, mono=True, align=1.0, alpha=a)
        if i == 3 and 900 <= n < 960:
            ring(c, kx0 + 52, y, 10 + 26 * (1 - ease_out(clamp01((n - 900) / 30))), BLUE, alpha=0.6 * (1 - clamp01((n - 900) / 30)))
        if i == 1 and 1070 <= n < 1130:
            # drain: amber flicker on the weight
            pass
    c.restore()
    # pipe
    draw_pipe(c, n)
    # particles
    draw_particles(c, n)


def target_weights(i, n):
    """Weight + color for target row i at frame n (drain amber, back to 100)."""
    if i == 3:
        return 100, BLUE
    if i == 1:
        if 1070 <= n < 1130:
            t = (n - 1070) / 60
            w = int(round(100 * (1 - smooth(t))))
            return w, AMBER
        if 1130 <= n < 1180:
            return 0, AMBER
        if 1180 <= n < 1240:
            t = (n - 1180) / 60
            w = int(round(100 * smooth(t)))
            return max(0, w), BLUE
        if n >= 1240:
            return 100, BLUE
    return 100, BLUE


def draw_pipe(c, n):
    draw = ease_out(clamp01((n - 790) / 26))
    if draw <= 0:
        return
    # capsule background
    rrect = sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(PX0, PY - 22, PX1, PY + 22), 22, 22)
    c.drawRRect(rrect, sk.Paint(Color4f=C(BG1, 0.9 * draw)))
    grad = sk.GradientShader.MakeLinear(
        [sk.Point(PX0, PY), sk.Point(PX1, PY)],
        [CI(GREEN), CI(BLUE)], None, sk.TileMode.kClamp)
    c.drawRRect(rrect, sk.Paint(Style=sk.Paint.kStroke_Style, StrokeWidth=2.0, Shader=grad))
    # labels under the pipe
    a = draw
    text(c, "instance events", (PX0 + PX1) / 2, PY + 46, size=18, color=FAINT, mono=True, alpha=a)
    # arrow head into kong
    ah = ease_out(clamp01((n - 812) / 14))
    if ah > 0:
        x = mix(PX0, PX1, ah)
        p = sk.Path()
        p.moveTo(x, PY - 12); p.lineTo(x + 16, PY); p.lineTo(x, PY + 12); p.close()
        c.drawPath(p, sk.Paint(Color4f=C(BLUE, 0.9 * ah)))


def draw_particles(c, n):
    if n < 830:
        return
    # 4th instance adds a denser stream from 900; drain thins it 1070..1180
    count = 7
    if n >= 900:
        count = 11
    if 1070 <= n < 1180:
        count = 5
    travel = 34  # frames across the pipe
    gap = 9
    for k in range(count):
        phase = ((n - 830) / travel) + k / count
        s = phase % 1.0
        x = mix(PX0 + 8, PX1 - 8, s)
        a = np.sin(min(1.0, min(s, 1 - s) * 6 + 0.12) * (np.pi / 2))
        a = clamp01(a) * 0.95
        col = mix(GREEN[0], BLUE[0], (x - PX0) / (PX1 - PX0)), mix(GREEN[1], BLUE[1], (x - PX0) / (PX1 - PX0)), mix(GREEN[2], BLUE[2], (x - PX0) / (PX1 - PX0))
        dot(c, x, PY + np.sin((s * 2.2 + k) * 2.4) * 6, 4.5, tuple(int(v) for v in col), alpha=a, glow=4)


# ---------- ACT 3: real console + grafana (CUT3 .. CUT5) ----------
_topo_img = None
_graf_img = None


def _images():
    global _topo_img, _graf_img
    if _topo_img is None:
        root = Path(__file__).resolve().parent.parent
        _topo_img = sk.Image.MakeFromEncoded(sk.Data.MakeFromFileName(str(root / "public" / "images" / "console-topology.png")))
        _graf_img = sk.Image.MakeFromEncoded(sk.Data.MakeFromFileName(str(root / "public" / "images" / "grafana-sync-loop.jpeg")))
    return _topo_img, _graf_img


TOPO_DOTS = [(1081, 379), (1081, 413), (1081, 575), (1081, 609), (1081, 643), (1081, 807), (1081, 841)]


def act3a(c, n):
    """Console topology screenshot with live pulse rings."""
    img, _ = _images()
    draw_bg(c)
    iw, ih = img.width(), img.height()
    t = smooth(clamp01(n - CUT3) / 288)
    s = mix(1.30, 1.52, t)
    cx = mix(700, 1055, t)
    cy = mix(430, 600, t)
    fx = 960 - cx * s
    fy = 540 - cy * s
    c.save()
    paint = sk.Paint()
    c.drawImageRect(img, sk.Rect.MakeXYWH(fx, fy, iw * s, ih * s), sk.SamplingOptions(sk.CubicResampler.Mitchell()), paint)
    c.restore()
    # dim corners slightly so copy reads
    shade = sk.Paint(Shader=sk.GradientShader.MakeLinear(
        [sk.Point(0, COPY_Y - 90), sk.Point(0, COPY_Y + 110)],
        [CI((0, 0, 0), 0.0), CI((0, 0, 0), 0.35), CI((0, 0, 0), 0.0)],
        [0.0, 0.55, 1.0], sk.TileMode.kClamp))
    c.drawPaint(shade)
    # pulse rings on the green connector dots
    for di, (ix, iy) in enumerate(TOPO_DOTS):
        px = ix * s + fx
        py = iy * s + fy
        ph = ((n + di * 9) % 42) / 42
        ring(c, px, py, 9 + ph * 22, GREEN, alpha=0.55 * (1 - ph), width=2.2)
        dot(c, px, py, 4, GREEN, alpha=0.85)
    # attribution chip
    if n >= CUT3 + 16:
        a = ease_out(clamp01((n - CUT3 - 16) / 12))
        chip(c, "console - topology view · refreshed every 2 s", 250, 990, size=19, fg=DIM, border=STROKE, alpha=a)
    draw_copy(c, n)


def act3b(c, n):
    """Grafana dashboard, highlight reconcile-duration / percentile panels."""
    _, img = _images()
    draw_bg(c)
    s = 1.2
    paint = sk.Paint()
    c.drawImageRect(img, sk.Rect.MakeXYWH(0, 0, img.width() * s, img.height() * s), sk.SamplingOptions(sk.CubicResampler.Mitchell()), paint)
    t = smooth(clamp01((n - CUT4 - 10) / 20))
    if t > 0:
        hl = sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(1402, 223, 1898, 576), 16, 16)
        c.drawRRect(hl, sk.Paint(Color4f=C(BLUE, 0.10 * t)))
        c.drawRRect(hl, sk.Paint(Color4f=C(BLUE, 0.85 * t), Style=sk.Paint.kStroke_Style, StrokeWidth=2.4))
        breathe = 0.5 + 0.5 * np.sin((n - CUT4) / 9)
        if breathe > 0.35:
            c.drawRRect(sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(1398, 219, 1902, 580), 18, 18),
                        sk.Paint(Color4f=C(BLUE, 0.16 * (breathe - 0.35) * t), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 10)))
        chip(c, "reconcile duration · P95", 1650, 200, size=19, fg=BLUE, border=BLUE, align=0.5,
             alpha=t * ease_out(clamp01((n - CUT4 - 24) / 12)))
    if n >= CUT4 + 16:
        a = ease_out(clamp01((n - CUT4 - 16) / 12))
        chip(c, "grafana · bundled dashboard - 34 panels", 250, 990, size=19, fg=DIM, border=STROKE, alpha=a)
    draw_copy(c, n)


# ---------- ACT 4: CTA (CUT5 .. END) ----------
MARK = "nacos-kong-sync"
CTA_LINES = [
    ("github.com/wssaidong/nacos-kong-sync", 2072),
    ("$ npx skills add wssaidong/nacos-kong-sync", 2096),
    ("wssaidong.github.io/nacos-kong-sync-website", 2120),
]


def act4(c, n):
    draw_bg(c)
    draw_copy(c, n)
    # ambient glow behind the mark
    ga = ease_out(clamp01((n - CUT5 - 60) / 40)) * 0.16
    if ga > 0:
        breathe = 0.5 + 0.5 * np.sin(n / 40)
        glow = sk.Paint(Shader=sk.GradientShader.MakeRadial(
            sk.Point(960, 470), 520,
            [CI(BLUE, ga * (0.7 + 0.3 * breathe)), CI(GREEN, ga * 0.5), CI((0, 0, 0), 0.0)],
            [0.0, 0.55, 1.0], sk.TileMode.kClamp))
        c.drawPaint(glow)
    mk_a = ease_out(clamp01((n - 2020) / 8))
    if mk_a <= 0:
        return
    # wordmark reveal: clip wipe left->right over 28f
    sh = T(MARK, 104, wght=600)
    p, ink = ts.ink_centered(sh, 960, 470)
    wipe = smooth(clamp01((n - 2020) / 28))
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(ink[0] - 4, ink[1] - 10, ink[0] - 4 + (ink[2] - ink[0] + 8) * wipe, ink[3] + 10))
    glow_text(c, MARK, 0, 0, size=0, color=INK, alpha=0) if False else None
    c.drawPath(p, sk.Paint(Color4f=C(INK, mk_a), AntiAlias=True))
    c.restore()
    if wipe >= 1 and n >= 2056:
        b = 0.5 + 0.5 * np.sin(n / 34)
        c.drawPath(p, sk.Paint(Color4f=C(BLUE, 0.05 + 0.04 * b), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 16)))
    cta_a = [ease_out(clamp01((n - f) / 10)) * max(0.0, 1 - smooth(clamp01((n - 2240) / 22))) for _, f in CTA_LINES]
    yy = 560
    for (s, _f), a in zip(CTA_LINES, cta_a):
        if a <= 0:
            continue
        dy = (1 - a) * 10
        if s.startswith("$"):
            text(c, "$", 960 - (T(s, 27, mono=True).width / 2), yy + dy, size=27, color=GREEN, mono=True, align=0.0, alpha=a)
        text(c, s.lstrip("$ "), 960, yy + dy, size=27, color=DIM, mono=True, alpha=a)
        yy += 56


# ---------- dispatcher ----------
SKILL_SCRIPTS = str(Path(__file__).resolve().parent.parent / ".agents" / "skills" / "cinetic-studio" / "scripts")
if SKILL_SCRIPTS not in sys.path:
    sys.path.append(SKILL_SCRIPTS)
import graphic as g


def scene(t, frame):
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    n = frame
    if n < CUT1:
        act1(c, n)
    elif n < CUT2:
        act2a(c, n)
    elif n < CUT3:
        act2b(c, n)
    elif n < CUT4:
        act3a(c, n)
    elif n < CUT5:
        act3b(c, n)
    else:
        act4(c, n)
    return g.rgb(surface.makeImageSnapshot())
