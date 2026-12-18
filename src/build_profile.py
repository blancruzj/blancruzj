#!/usr/bin/env python3
"""Profile README panels for github.com/blancruzj: an 8-bit development board.

The light theme is a green board with a yellow-green character LCD; the dark theme is a black board with a
blue backlit LCD. Every text lives in profile.json; this file only draws.

    python src/build_profile.py            -> dist/*.svg

Standard library only. Everything sits on a pixel grid and is drawn as rectangles (no image files), so it
stays crisp at any zoom. Animations keep every important element visible on every frame, so a viewer that
pauses an image off screen still shows it whole. Each panel comes in a wide (desktop) and a narrow (phone,
under 600 px) layout; the README picks one with <picture>. Fonts travel inside each SVG, because GitHub
shows README images without external files. npm versions are read on every run.
"""
import base64
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist"
CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
METRICS = json.loads((ROOT / "src" / "font_metrics.json").read_text(encoding="utf-8"))
LCD_FONT = json.loads((ROOT / "src" / "lcd_font.json").read_text(encoding="utf-8"))
AVATAR = json.loads((ROOT / "src" / "avatar64.json").read_text(encoding="utf-8"))

THEMES = {
    "light": dict(  # green solder mask, gold pads, yellow-green STN LCD
        board="#1e6a3a", edge="#134a27", trace="#2c8a4e", hi="#6fd393", silk="#f3f1e4", pad="#d8b24a",
        pad_lo="#9c7c2a", chip="#1a1a1a", chip_hi="#3b3b3b", lcd="#b8c98a", lcd_off="#a7b977", lcd_on="#1e2a13",
        bezel="#0f0f0f", tone=["#1c2a14", "#566d36", "#9fb468", "#d2e09a"], tft_bg="#c4362b",
        led="#ff3b30", led_g="#46ff7a", term="#c5d49a", term_ink="#1e2a13", term_dim="#55703a", term_hot="#b3261e"),
    "dark": dict(  # matte black board, gold pads, blue backlit LCD
        board="#161616", edge="#2c2c2c", trace="#2b2b2b", hi="#4f6fff", silk="#e9e9e9", pad="#d8b24a",
        pad_lo="#9c7c2a", chip="#060606", chip_hi="#2b2b2b", lcd="#1f40d8", lcd_off="#2a4ef0", lcd_on="#eaf1ff",
        bezel="#050505", tone=["#0a1238", "#1b34b8", "#5a7dff", "#e6eeff"], tft_bg="#c4362b",
        led="#ff3b30", led_g="#46ff7a", term="#0b1240", term_ink="#e6eeff", term_dim="#6f86ff", term_hot="#ff6b5e"),
}

FONTS = {"ps2p": ("PS2P", "press-start-2p-latin-400-normal.woff2", "'Courier New',monospace"),
         "vt": ("VT", "vt323-latin-400-normal.woff2", "'Courier New',monospace")}


def width(s, font, size):
    m = METRICS[font]
    return sum(m.get(ch, 1000 if font == "ps2p" else 400) for ch in s) * size / 1000


def wrap(s, font, size, maxw):
    lines, cur = [], ""
    for word in s.split():
        test = f"{cur} {word}".strip()
        if cur and width(test, font, size) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


# ── svg document ──────────────────────────────────────────────────────────────────────────────────
class Svg:
    def __init__(self, w, h, theme, title, desc):
        self.w, self.h, self.t, self.title, self.desc = w, h, THEMES[theme], title, desc
        self.parts, self.fonts, self.css, self.defs, self.ids = [], set(), [], [], set()

    def add(self, s):
        self.parts.append(s)

    def defn(self, key, s):
        if key not in self.ids:
            self.ids.add(key)
            self.defs.append(s)

    def style(self, s):
        if s not in self.css:
            self.css.append(s)

    def text(self, x, y, s, font, size, fill, anchor="start", extra=""):
        self.fonts.add(font)
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        self.add(f'<text x="{x:.0f}" y="{y:.0f}" class="{font}" font-size="{size}" fill="{fill}"{a}{extra}>{escape(s)}</text>')

    def render(self):
        faces = []
        for key in sorted(self.fonts):
            fam, file, fb = FONTS[key]
            data = base64.b64encode((ROOT / "assets" / "fonts" / file).read_bytes()).decode()
            faces.append(f"@font-face{{font-family:{fam};src:url(data:font/woff2;base64,{data}) format('woff2')}}"
                         f".{key}{{font-family:{fam},{fb};font-variant-ligatures:none;font-feature-settings:'liga' 0}}")
        css = "".join(faces) + "".join(self.css) + \
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}" role="img" aria-labelledby="t d" shape-rendering="crispEdges">'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
                f"<defs><style>{css}</style>{''.join(self.defs)}</defs>{''.join(self.parts)}</svg>")


# ── pixel helpers ─────────────────────────────────────────────────────────────────────────────────
def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{fill}"{extra}/>'


def pixel_box(x, y, w, h, fill, step=4, corner=2, extra=""):
    """A rectangle with stair-stepped corners, the way a sprite would draw it."""
    out = []
    for i in range(corner):
        inset = (corner - i) * step
        out.append(f"M{x + inset} {y + i * step}h{w - 2 * inset}v{step}h{-(w - 2 * inset)}z")
        out.append(f"M{x + inset} {y + h - (i + 1) * step}h{w - 2 * inset}v{step}h{-(w - 2 * inset)}z")
    out.append(f"M{x} {y + corner * step}h{w}v{h - 2 * corner * step}h{-w}z")
    return f'<path d="{"".join(out)}" fill="{fill}"{extra}/>'


def sprite(rows, colors, x, y, s):
    """rows: strings of palette keys ('.' = clear). One path per colour, runs merged along each row."""
    paths = {}
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            ch = row[i]
            if ch == "." or ch not in colors:
                i += 1
                continue
            k = i
            while k < len(row) and row[k] == ch:
                k += 1
            paths.setdefault(ch, []).append(f"M{x + i * s} {y + j * s}h{(k - i) * s}v{s}h{-(k - i) * s}z")
            i = k
    return "".join(f'<path d="{"".join(d)}" fill="{colors[ch]}"/>' for ch, d in paths.items())


def hole(svg, cx, cy):
    t = svg.t
    rows = ["..####..", ".######.", "###..###", "##....##", "##....##", "###..###", ".######.", "..####.."]
    svg.add(sprite(rows, {"#": t["pad"]}, cx - 16, cy - 16, 4))
    svg.add(rect(cx - 8, cy - 8, 16, 16, t["bezel"] if svg.t is THEMES["light"] else "#000"))


def board(svg, x, y, w, h, label=""):
    t = svg.t
    svg.add(pixel_box(x + 6, y + 6, w, h, "#000", step=6, corner=2, extra=' opacity=".25"'))
    svg.add(pixel_box(x, y, w, h, t["edge"], step=6, corner=2))
    svg.add(pixel_box(x + 4, y + 4, w - 8, h - 8, t["board"], step=6, corner=2))
    svg.add(f'<rect x="{x + 16}" y="{y + 16}" width="{w - 32}" height="{h - 32}" fill="none" stroke="{t["silk"]}" '
            f'stroke-width="2" stroke-dasharray="8 6" opacity=".35"/>')
    for (hx, hy) in [(x + 30, y + 30), (x + w - 30, y + 30), (x + 30, y + h - 30), (x + w - 30, y + h - 30)]:
        hole(svg, hx, hy)
    if label:
        svg.text(x + w - 52, y + h - 22, label, "ps2p", 8, t["silk"], anchor="end", extra=' opacity=".8"')


def header_pins(svg, x, y, n, labels=None, vertical=False, step=20):
    t = svg.t
    if vertical:
        svg.add(rect(x - 2, y - 2, 20, n * step + 2, t["chip"]))
    else:
        svg.add(rect(x - 2, y - 2, n * step + 2, 20, t["chip"]))
    for i in range(n):
        px, py = (x, y + i * step) if vertical else (x + i * step, y)
        svg.add(rect(px + 4, py + 4, 8, 8, t["pad"]) + rect(px + 4, py + 8, 8, 4, t["pad_lo"]))
        if labels and i < len(labels) and labels[i]:
            if vertical:
                svg.text(px + 26, py + 13, labels[i], "ps2p", 8, t["silk"])
            else:
                svg.text(px + 8, py + 34, labels[i], "ps2p", 6, t["silk"], anchor="middle")


def led(svg, x, y, color, label, anim="", k=1):
    t = svg.t
    style = f' style="animation:{anim}"' if anim else ""
    svg.add(f'<g{style}>' + rect(x - 6 * k, y - 6 * k, 24 * k, 24 * k, color, ' opacity=".25"')
            + rect(x - 2 * k, y - 2 * k, 16 * k, 16 * k, color, ' opacity=".45"')
            + rect(x, y, 12 * k, 12 * k, color) + rect(x + 2 * k, y + 2 * k, 4 * k, 4 * k, "#fff", ' opacity=".8"') + "</g>")
    svg.add(rect(x - 2 * k, y + 14 * k, 16 * k, 4 * k, t["pad"]))
    svg.text(x + 6 * k, y + 34 * k, label, "ps2p", 8 * k, t["silk"], anchor="middle")


def chip(svg, x, y, w, h, label, sub="", pins=8):
    t = svg.t
    pitch = (h - 16) / pins
    for i in range(pins):
        py = y + 8 + i * pitch + pitch / 2 - 4
        svg.add(rect(x - 12, py, 12, 8, t["pad"]) + rect(x + w, py, 12, 8, t["pad"]))
    svg.add(rect(x, y, w, h, t["chip"]) + rect(x, y, w, 4, t["chip_hi"]) + rect(x + 8, y + 8, 8, 8, t["chip_hi"]))
    svg.text(x + w / 2, y + h / 2 + 2, label, "ps2p", 8, t["silk"], anchor="middle")
    if sub:
        svg.text(x + w / 2, y + h / 2 + 16, sub, "ps2p", 6, "#9a9a9a", anchor="middle")


# ── character LCD (16 x 2) ────────────────────────────────────────────────────────────────────────
def glyph_path(ch, x0, y0, d):
    rows = LCD_FONT.get(ch) or LCD_FONT.get(ch.upper()) or LCD_FONT["?"]
    out = []
    for j, bits in enumerate(rows):
        for i in range(8):
            if bits >> (7 - i) & 1:
                out.append(f"M{x0 + i * d} {y0 + j * d}h{d - 1}v{d - 1}h{-(d - 1)}z")
    return "".join(out)


def char_lcd(svg, x, y, phrases, d=3, cols=16, key="l"):
    """A 16x2 character LCD module with its PCB, header and backlight. Types each phrase, holds, clears."""
    t = svg.t
    cw, ch_, gap = 8 * d, 8 * d, d
    dw = cols * (cw + gap) - gap
    dh = 2 * ch_ + 2 * gap
    mx, my = x, y
    mw, mh = dw + 64, dh + 76
    # module PCB (always green-ish/blue-ish like real modules) and header
    mod = "#0f4424" if svg.t is THEMES["light"] else "#0d1f5c"
    svg.add(rect(mx + 4, my + 4, mw, mh, "#000", ' opacity=".3"') + rect(mx, my, mw, mh, mod))
    for (hx, hy) in [(mx + 12, my + 12), (mx + mw - 20, my + 12), (mx + 12, my + mh - 20), (mx + mw - 20, my + mh - 20)]:
        svg.add(rect(hx, hy, 8, 8, t["pad"]) + rect(hx + 2, hy + 2, 4, 4, "#000"))
    for i in range(16):
        svg.add(rect(mx + 40 + i * 10, my + 6, 6, 6, t["pad"]))
    # bezel and glass
    bx, by = mx + 20, my + 24
    svg.add(rect(bx, by, dw + 24, dh + 28, t["bezel"]))
    gx, gy = bx + 12, by + 14
    svg.add(rect(gx - 6, gy - 6, dw + 12, dh + 12, t["lcd"]))
    # unlit cells
    off = []
    for r in range(2):
        for c in range(cols):
            cx0, cy0 = gx + c * (cw + gap), gy + r * (ch_ + 2 * gap)
            off.append(f"M{cx0} {cy0}h{cw - 1}v{ch_ - 1}h{-(cw - 1)}z")
    svg.add(f'<path d="{"".join(off)}" fill="{t["lcd_off"]}"/>')
    # schedule: phrase 0 starts typed (frame 0 shows it), holds, clears; then each phrase types, holds, clears
    type_s, hold, gap_s = 0.07, 2.8, 0.4
    spans, tt = [], 0.0
    n0 = sum(len(s) for s in phrases[0])
    spans.append((0, None, 0.0, hold)); tt = hold
    clear = {0: tt}
    tt += gap_s
    starts = {}
    for k in range(1, len(phrases)):
        starts[k] = tt
        n = sum(len(s) for s in phrases[k])
        tt += n * type_s + hold
        clear[k] = tt
        tt += gap_s
    starts[0] = tt
    tt += n0 * type_s
    T = tt
    for k, ph in enumerate(phrases):
        idx = 0
        for r, line in enumerate(ph[:2]):
            line = line[:cols]
            for c, chh in enumerate(line):
                if chh != " ":
                    appear = starts[k] + idx * type_s
                    if k == 0:
                        kt = f"0;{clear[0] / T:.5f};{appear / T:.5f}"
                        vals = "1;0;1"
                    else:
                        kt = f"0;{appear / T:.5f};{clear[k] / T:.5f}"
                        vals = "0;1;0"
                    cx0, cy0 = gx + c * (cw + gap), gy + r * (ch_ + 2 * gap)
                    svg.add(f'<path d="{glyph_path(chh, cx0, cy0, d)}" fill="{t["lcd_on"]}" opacity="{1 if k == 0 else 0}">'
                            f'<animate attributeName="opacity" dur="{T:.2f}s" repeatCount="indefinite" calcMode="discrete" '
                            f'keyTimes="{kt}" values="{vals}"/></path>')
                idx += 1
    return mw, mh


# ── portrait on a small colour TFT ────────────────────────────────────────────────────────────────
def tft(svg, x, y, s):
    t = svg.t
    n = AVATAR["n"]
    side = n * s
    svg.add(rect(x - 24 + 6, y - 24 + 6, side + 48, side + 60, "#000", ' opacity=".3"'))
    svg.add(rect(x - 24, y - 24, side + 48, side + 60, "#0d1f5c" if t is THEMES["dark"] else "#0f4424"))
    svg.add(rect(x - 12, y - 12, side + 24, side + 24, t["bezel"]))
    svg.add(rect(x, y, side, side, t["tft_bg"]))
    colors = {str(i): c for i, c in enumerate(t["tone"])}
    svg.add(sprite(AVATAR["rows"], colors, x, y, s))
    # scanline shimmer: one bright line that sweeps down the screen
    svg.style("@keyframes scan{0%{transform:translateY(0)}100%{transform:translateY(var(--h))}}")
    svg.add(f'<rect x="{x}" y="{y}" width="{side}" height="{s}" fill="#fff" opacity=".18" style="--h:{side - s}px;animation:scan 3.2s steps({n}) infinite"/>')
    for i in range(8):
        svg.add(rect(x + side / 2 - 40 + i * 10, y + side + 22, 6, 6, t["pad"]))
    svg.text(x + side / 2, y + side + 50, "TFT 64x64", "ps2p", 8, t["silk"], anchor="middle")


# ── hero ──────────────────────────────────────────────────────────────────────────────────────────
def hero(theme, narrow):
    W, H = (600, 960) if narrow else (1000, 490)
    svg = Svg(W, H, theme, f"{CFG['name']} ({CFG['handle']}), {CFG['role']}",
              f"{CFG['role']} in {CFG['place']}. A pixel-art development board: a small screen shows a pixel portrait "
              "of Jorge, a character LCD types: " + " / ".join(" ".join(p) for p in CFG["lcd"]))
    t = svg.t
    svg.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:.15}}")
    svg.style("@keyframes txrx{0%,100%{opacity:1}20%{opacity:.2}35%{opacity:1}60%{opacity:.25}70%{opacity:1}}")
    svg.style("@keyframes flow{to{stroke-dashoffset:-64}}")
    board(svg, 8, 8, W - 16, H - 16)
    if narrow:
        L = dict(tx=W / 2, ty=118, anchor="middle", size=40, role=12, tft=(172, 236), lcd=(53, 584),
                 leds=(64, 768), mcu=(322, 752), reset=(500, 760), xtal=(420, 866), pins=(80, 862, 14),
                 traces=["M300 548V584", "M150 714V768", "M370 714V752", "M418 784H500", "M370 816V870H420"])
    else:
        L = dict(tx=48, ty=122, anchor="start", size=48, role=14, tft=(676, 66), lcd=(48, 222),
                 leds=(64, 392), mcu=(468, 384), reset=(300, 390), xtal=(378, 398), pins=(676, 424, 10),
                 traces=["M541 286H600V200H652", "M564 416H620V440H676", "M516 384V352", "M426 410H468", "M240 398H300"])
    # traces with travelling signal pixels (drawn first, parts sit on top)
    for i, p in enumerate(L["traces"]):
        svg.add(f'<path d="{p}" fill="none" stroke="{t["trace"]}" stroke-width="8" stroke-linecap="square"/>')
        svg.add(f'<path d="{p}" fill="none" stroke="{t["hi"]}" stroke-width="8" stroke-dasharray="8 56" '
                f'style="animation:flow {1.6 + i * .4:.1f}s linear infinite"/>')
    # silkscreen title
    handle, tx, ty, a = CFG["handle"].upper(), L["tx"], L["ty"], L["anchor"]
    svg.text(tx + 4, ty + 4, handle, "ps2p", L["size"], t["edge"], anchor=a)
    svg.text(tx, ty, handle, "ps2p", L["size"], t["silk"], anchor=a)
    svg.text(tx, ty + 36, CFG["role"].upper(), "ps2p", L["role"], t["pad"], anchor=a)
    svg.text(tx, ty + 66, CFG["place"].upper(), "vt", 24, t["silk"], anchor=a, extra=' opacity=".9"')
    char_lcd(svg, *L["lcd"], CFG["lcd"])
    tft(svg, *L["tft"], 4)
    chip(svg, *L["mcu"], 96, 64, "JBC-32", "8-BIT MCU", pins=4)
    xx, xy = L["xtal"]
    svg.add(rect(xx, xy, 48, 24, "#cfcfcf") + rect(xx + 4, xy + 4, 40, 16, "#a0a0a0"))
    svg.text(xx + 24, xy + 42, "16MHz", "ps2p", 6, t["silk"], anchor="middle")
    lx, ly = L["leds"]
    led(svg, lx, ly, t["led_g"], "PWR")
    led(svg, lx + 56, ly, t["led"], "L", "blink 1s steps(1) infinite")
    led(svg, lx + 112, ly, "#ffb02e", "TX", "txrx .9s linear infinite")
    led(svg, lx + 168, ly, "#ffb02e", "RX", "txrx 1.3s linear infinite")
    rx, ry = L["reset"]
    svg.add(rect(rx, ry, 40, 40, "#8c8c8c") + rect(rx + 4, ry + 4, 32, 32, "#b5b5b5") + rect(rx + 12, ry + 12, 16, 16, "#2b2b2b"))
    svg.text(rx + 20, ry + 56, "RESET", "ps2p", 6, t["silk"], anchor="middle")
    px, py, n = L["pins"]
    names = ["5V", "GND", "TX", "RX", "SDA", "SCL", "D13", "A0", "3V3", "IO", "D2", "D3", "D4", "D5"]
    header_pins(svg, px, py, n, [names[i // 2] if i % 2 == 0 else "" for i in range(n)])
    svg.text(64 if not narrow else W / 2, H - 28, CFG["board_label"], "ps2p", 8, t["silk"],
             anchor="start" if not narrow else "middle", extra=' opacity=".75"')
    return svg


# ── shared bits for the smaller panels ────────────────────────────────────────────────────────────
SPRITES = {  # 12x12, '#' = ink, '+' = accent
    "chip": ["............", "..#.#..#.#..", ".##########.", ".#........#.", "##.++.....##", ".#.++.....#.",
             "##........##", ".#........#.", "##........##", ".##########.", "..#.#..#.#..", "............"],
    "screen": ["############", "#..........#", "#.++.###...#", "#..........#", "#.###.##...#", "#..........#",
               "#.#.####...#", "#..........#", "############", "....####....", "...######...", "............"],
    "cloud": ["............", ".....###....", "....#...#...", "..###....#..", ".#........#.", "#..........#",
              "#..........#", ".##########.", "............", "...+....+...", "...+....+...", "..+++..+++.."],
    "bot": [".....++.....", ".....##.....", "..########..", ".#........#.", ".#.++..++.#.", ".#.++..++.#.",
            ".#........#.", ".#..####..#.", "..########..", "...#....#...", "..##....##..", "............"],
}


def tab(svg, x, y, ref, label):
    """Silkscreen reference designator, like the J1 / U1 marks printed next to parts."""
    t = svg.t
    w = width(ref, "ps2p", 10) + 16
    svg.add(rect(x, y, w, 22, t["silk"]))
    svg.text(x + 8, y + 16, ref, "ps2p", 10, t["board"])
    svg.text(x + w + 10, y + 16, label, "ps2p", 10, t["silk"])


# ── serial boot log (career levels) ───────────────────────────────────────────────────────────────
def boot(theme, narrow):
    lv = CFG["boot"]
    W = 600 if narrow else 1000
    rows = 2 if narrow else 1
    lh = 30 if not narrow else 34
    notes = sum(1 for b in lv if b.get("note"))
    H = 150 + (len(lv) * rows + notes) * lh + (96 if narrow else 88)
    svg = Svg(W, H, theme, "Boot log: the path so far",
              " ".join(f"{b['name']}: {b['line']}." + (f" {b['note']}." if b.get("note") else "") for b in lv))
    t = svg.t
    svg.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}")
    board(svg, 8, 8, W - 16, H - 16)
    tab(svg, 60, 46, "J1", "SERIAL MONITOR · 115200 BAUD")
    # monitor window
    wx, wy, ww, wh = 60, 84, W - 120, H - 140
    svg.add(rect(wx + 6, wy + 6, ww, wh, "#000", ' opacity=".3"') + rect(wx, wy, ww, wh, t["bezel"]))
    svg.add(rect(wx + 8, wy + 8, ww - 16, wh - 16, t["term"]))
    ink, dim, hot = t["term_ink"], t["term_dim"], t["term_hot"]
    fs = 26 if not narrow else 30
    x0, y = wx + 28, wy + 44
    svg.text(x0, y, "> jbc-32 --boot", "vt", fs, dim)
    y += lh + 6
    for b in lv:
        run = b["tag"] == "RUN"
        tag = "[RUN ]" if run else "[ OK ]"
        svg.text(x0, y, tag, "vt", fs, hot if run else ink)
        sx = x0 + width("[ OK ] ", "vt", fs)
        svg.add(sprite(SPRITES[b["sprite"]], {"#": ink, "+": hot}, sx, y - 22, 2))
        nx = sx + 34
        svg.text(nx, y, b["name"].upper(), "vt", fs, ink)
        if narrow:
            y += lh
            svg.text(x0 + 24, y, b["line"], "vt", fs, dim)
        else:
            svg.text(x0 + 300, y, b["line"], "vt", fs, dim)
        y += lh
        if b.get("note"):
            svg.text(x0 + (24 if narrow else 300), y, "+ " + b["note"], "vt", fs, hot)
            y += lh
    svg.text(x0, y, "> ready", "vt", fs, dim)
    svg.add(rect(x0 + width("> ready ", "vt", fs), y - 20, 12, 22, ink, ' style="animation:blink 1s steps(1) infinite"'))
    return svg


# ── pinout (tools) ────────────────────────────────────────────────────────────────────────────────
EMBEDDED = {"C / C++", "ESP32", "STM32", "Arduino", "Raspberry Pi", "PLC"}


def pinout(theme, narrow):
    pins = CFG["pinout"]
    half = len(pins) // 2
    W = 600 if narrow else 1000
    pitch = 30 if narrow else 24
    fs = 12 if narrow else 10
    body_w = 120 if narrow else 170
    top = 120
    H = top + half * pitch + (150 if narrow else 80)
    svg = Svg(W, H, theme, "Pinout: the tools I work with",
              "Core: " + ", ".join(p for p, c in pins if c) + ". Also: " + ", ".join(p for p, c in pins if not c) + ".")
    t = svg.t
    svg.style("@keyframes scan{0%{transform:translateY(0)}100%{transform:translateY(var(--h))}}")
    board(svg, 8, 8, W - 16, H - 16)
    tab(svg, 60, 46, "U3", f"PINOUT · {CFG['pinout_chip']}")
    cx = (W / 2 if narrow else 400) - body_w / 2
    cy = top - 10
    ch = half * pitch + 20
    # chip body
    svg.add(rect(cx + 6, cy + 6, body_w, ch, "#000", ' opacity=".3"') + rect(cx, cy, body_w, ch, t["chip"]))
    svg.add(rect(cx + body_w / 2 - 14, cy, 28, 10, t["board"]))  # notch
    svg.add(rect(cx + 12, cy + 18, 8, 8, t["chip_hi"]))
    label_x = cx + body_w / 2
    chip_name = CFG["pinout_chip"]
    for i, chh in enumerate(chip_name):  # vertical marking
        svg.text(label_x, cy + 60 + i * (fs + 10), chh, "ps2p", fs + 2, t["silk"], anchor="middle")
    colors = {"core": t["led"], "embedded": t["pad"], "stack": t["silk"]}

    def kind(name, core):
        return "core" if core else ("embedded" if name in EMBEDDED else "stack")
    for side in (0, 1):
        for k in range(half):
            idx = k if side == 0 else len(pins) - 1 - k  # DIP numbering: down the left, up the right
            name, core = pins[idx]
            y = cy + 10 + k * pitch + pitch / 2
            if side == 0:
                px = cx - 18
            else:
                px = cx + body_w
            svg.add(rect(px, y - 4, 18, 8, t["pad"]))
            num = str(idx + 1)
            svg.text(cx + (14 if side == 0 else body_w - 14), y + 4, num, "ps2p", 6, "#8a8a8a",
                     anchor="start" if side == 0 else "end")
            kd = kind(name, core)
            w = width(name, "ps2p", fs) + 14
            h = fs + 10
            gx = px - 12 - w if side == 0 else px + 18 + 12
            svg.add(rect(px - 12 if side == 0 else px + 18, y - 1, 12, 2, t["silk"]))
            if kd == "core":
                svg.add(rect(gx, y - h / 2, w, h, colors[kd]))
                svg.text(gx + 7, y + fs / 2, name, "ps2p", fs, "#fff")
            else:
                svg.add(f'<rect x="{gx:.0f}" y="{y - h / 2:.0f}" width="{w:.0f}" height="{h:.0f}" fill="none" '
                        f'stroke="{colors[kd]}" stroke-width="2"/>')
                svg.text(gx + 7, y + fs / 2, name, "ps2p", fs, colors[kd])
    # a probe pulse that walks down the left pins
    sh = (half - 1) * pitch
    svg.add(f'<rect x="{cx - 18}" y="{cy + 10 + pitch / 2 - 4:.0f}" width="18" height="8" fill="#fff" opacity=".85" '
            f'style="--h:{sh}px;animation:scan {half * .35:.1f}s steps({half - 1}) infinite"/>')
    # legend: along the bottom on phones, as a datasheet box on the right on desktop
    items = [("core", "CORE", "daily drivers"), ("stack", "STACK", "in production"),
             ("embedded", "EMBEDDED", "where I started")]

    def swatch(x, y, kd):
        if kd == "core":
            svg.add(rect(x, y - 12, 18, 14, colors[kd]))
        else:
            svg.add(f'<rect x="{x:.0f}" y="{y - 12}" width="18" height="14" fill="none" stroke="{colors[kd]}" stroke-width="2"/>')
    if narrow:
        ly = H - 64
        total = sum(width(lbl, "ps2p", 10) + 40 for _, lbl, _ in items) + 30 * (len(items) - 1)
        lx = W / 2 - total / 2
        for kd, lbl, _ in items:
            swatch(lx, ly, kd)
            svg.text(lx + 28, ly, lbl, "ps2p", 10, t["silk"])
            lx += width(lbl, "ps2p", 10) + 40 + 30
    else:
        bx, by, bw = 712, cy, 236
        svg.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{ch}" fill="none" stroke="{t["silk"]}" stroke-width="2" stroke-dasharray="6 6" opacity=".6"/>')
        svg.text(bx + 18, by + 32, "DATASHEET", "ps2p", 10, t["pad"])
        y = by + 76
        for kd, lbl, note in items:
            swatch(bx + 18, y, kd)
            svg.text(bx + 46, y, lbl, "ps2p", 10, t["silk"])
            svg.text(bx + 46, y + 26, note, "vt", 22, t["silk"], extra=' opacity=".8"')
            y += 70
        for i, (k, v) in enumerate([("PACKAGE", "DIP-28"), ("ORIGIN", "MERIDA, MX")]):
            svg.text(bx + 18, by + ch - 44 + i * 24, k, "ps2p", 8, t["silk"], extra=' opacity=".7"')
            svg.text(bx + bw - 18, by + ch - 44 + i * 24, v, "ps2p", 8, t["silk"], anchor="end")
    return svg


# ── footer: the main loop ─────────────────────────────────────────────────────────────────────────
def footer(theme, narrow):
    W, H = (600, 320) if narrow else (1000, 220)
    svg = Svg(W, H, theme, "void loop() { keepBuilding(); }", CFG["agents_note"].lstrip("/ ") + ".")
    t = svg.t
    svg.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}")
    svg.style("@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}")
    board(svg, 8, 8, W - 16, H - 16)
    fs = 30 if narrow else 28
    if narrow:
        wx, wy, ww, wh = 60, 52, W - 120, 176
    else:
        wx, wy, ww, wh = 60, 44, 620, 132
    svg.add(rect(wx + 6, wy + 6, ww, wh, "#000", ' opacity=".3"') + rect(wx, wy, ww, wh, t["bezel"]))
    svg.add(rect(wx + 8, wy + 8, ww - 16, wh - 16, t["term"]))
    ink, dim, hot = t["term_ink"], t["term_dim"], t["term_hot"]
    y = wy + 38
    for line in CFG["loop"]:
        svg.text(wx + 26, y, line, "vt", fs, ink, extra=' xml:space="preserve"')
        y += fs - 2
    svg.text(wx + 26, y + 4, CFG["agents_note"], "vt", fs, dim)
    cx = wx + 26 + width(CFG["agents_note"], "vt", fs) + 6
    svg.add(rect(cx, y - 18, 12, 22, ink, ' style="animation:blink 1s steps(1) infinite"'))
    # a little robot waving goodbye
    if narrow:
        s, rx, ry, tx, ty, anchor = 4, 72, 244, 136, 262, "start"
    else:
        s, rx, ry, tx, ty, anchor = 6, 784, 52, 820, 156, "middle"
    svg.add('<g style="animation:bob 1.6s steps(2) infinite">' +
            sprite(SPRITES["bot"], {"#": t["silk"], "+": t["led"]}, rx, ry, s) + "</g>")
    svg.text(tx, ty, "SEE YOU IN", "ps2p", 10 if narrow else 8, t["silk"], anchor=anchor)
    svg.text(tx, ty + 18, "THE NEXT COMMIT", "ps2p", 10 if narrow else 8, t["pad"], anchor=anchor)
    return svg


# ── build ─────────────────────────────────────────────────────────────────────────────────────────
PANELS = {"hero": hero, "boot": boot, "pinout": pinout, "footer": footer}


def main():
    OUT.mkdir(exist_ok=True)
    only = sys.argv[1:] or list(PANELS)
    for name in only:
        for theme in ("light", "dark"):
            for narrow in (False, True):
                svg = PANELS[name](theme, narrow)
                fn = OUT / f"{name}{'-narrow' if narrow else ''}-{theme}.svg"
                fn.write_text(svg.render(), encoding="utf-8")
                print(f"{fn.relative_to(ROOT)}  {fn.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
