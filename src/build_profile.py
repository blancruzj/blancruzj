#!/usr/bin/env python3
"""Profile README panels for github.com/blancruzj: an 8-bit development board.

The light theme is a green board with a yellow-green character LCD; the dark theme is a black board with a
blue backlit LCD. Every text lives in profile.json; this file only draws.

    python src/build_profile.py            -> dist/*.svg

Standard library only. Everything sits on a pixel grid and is drawn as rectangles (no image files), so it
stays crisp at any zoom. Animations keep every important element visible on every frame, so a viewer that
pauses an image off screen still shows it whole. There is one layout per panel: GitHub keeps only the
prefers-color-scheme part of a <picture> media query, so the README can switch themes but not widths. Fonts travel inside each SVG, because GitHub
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

THEMES = {
    "light": dict(  # green solder mask, gold pads, yellow-green STN LCD
        board="#1e6a3a", edge="#134a27", trace="#2c8a4e", hi="#6fd393", silk="#f3f1e4", pad="#d8b24a",
        pad_lo="#9c7c2a", chip="#1a1a1a", chip_hi="#3b3b3b", lcd="#b8c98a", lcd_off="#a7b977", lcd_on="#1e2a13",
        bezel="#0f0f0f", oled="#a8ecff", module="#0f4424",
        led="#ff3b30", led_g="#46ff7a", term="#c5d49a", term_ink="#1e2a13", term_dim="#55703a", term_hot="#b3261e"),
    "dark": dict(  # matte black board, gold pads, blue backlit LCD
        board="#161616", edge="#2c2c2c", trace="#2b2b2b", hi="#4f6fff", silk="#e9e9e9", pad="#d8b24a",
        pad_lo="#9c7c2a", chip="#060606", chip_hi="#2b2b2b", lcd="#1f40d8", lcd_off="#2a4ef0", lcd_on="#eaf1ff",
        bezel="#050505", oled="#a8ecff", module="#0d1f5c",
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
def glyph_path(ch, x0, y0, d, gap=1):
    rows = LCD_FONT.get(ch) or LCD_FONT.get(ch.upper()) or LCD_FONT["?"]
    out = []
    for j, bits in enumerate(rows):
        for i in range(8):
            if bits >> (7 - i) & 1:
                out.append(f"M{x0 + i * d} {y0 + j * d}h{d - gap}v{d - gap}h{-(d - gap)}z")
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
    mod = t["module"]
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


# ── 128x64 OLED: what Jorge builds, AI <-> MCP <-> API ──────────────────────────────────────────
SPRITES = {  # 12x12, '#' = ink, '+' = accent
    "chip": ["............", "..#.#..#.#..", ".##########.", ".#........#.", "##.++.....##", ".#.++.....#.",
             "##........##", ".#........#.", "##........##", ".##########.", "..#.#..#.#..", "............"],
    "screen": ["############", "#..........#", "#.++.###...#", "#..........#", "#.###.##...#", "#..........#",
               "#.#.####...#", "#..........#", "############", "....####....", "...######...", "............"],
    "cloud": ["............", ".....###....", "....#...#...", "..###....#..", ".#........#.", "#..........#",
              "#..........#", ".##########.", "............", "...+....+...", "...+....+...", "..+++..+++.."],
    "bot": [".....++.....", ".....##.....", "..########..", ".#........#.", ".#.++..++.#.", ".#.++..++.#.",
            ".#........#.", ".#..####..#.", "..########..", "...#....#...", "..##....##..", "............"],
    "server": ["############", "#..........#", "#.###...++.#", "############", "#..........#", "#.###...++.#",
               "############", "#..........#", "#.###...++.#", "############", "...#....#...", "..###..###.."],
}


def oled(svg, x, y, s=2):
    """SSD1306-style 128x64 OLED module on I2C. Shows an agent, an MCP server and an API trading packets."""
    t = svg.t
    gw, gh = 128 * s, 64 * s
    mw, mh = gw + 48, gh + 72
    svg.add(rect(x + 5, y + 5, mw, mh, "#000", ' opacity=".3"') + rect(x, y, mw, mh, t["module"]))
    for i, lbl in enumerate(["GND", "VCC", "SCL", "SDA"]):  # the usual 4-pin I2C header
        px = x + mw / 2 - 66 + i * 36
        svg.add(rect(px, y + 8, 12, 12, t["pad"]) + rect(px + 4, y + 12, 4, 4, "#000"))
        svg.text(px + 6, y + 32, lbl, "ps2p", 6, t["silk"], anchor="middle")
    gx, gy = x + 24, y + 44
    svg.add(rect(gx - 8, gy - 8, gw + 16, gh + 16, t["bezel"]) + rect(gx, gy, gw, gh, "#03060a"))
    ink = t["oled"]
    P = lambda lx, ly: (gx + lx * s, gy + ly * s)  # logical pixel -> screen
    for name, lx in (("bot", 6), ("chip", 52), ("server", 98)):
        sx, sy = P(lx, 6)
        svg.add(sprite(SPRITES[name], {"#": ink, "+": ink}, sx, sy, 2 * s))
    for word, cx in (("AI", 18), ("MCP", 64), ("API", 110)):
        lx = cx - len(word) * 4
        svg.add(f'<path d="{"".join(glyph_path(ch, *P(lx + i * 8, 34), s, 0) for i, ch in enumerate(word))}" fill="{ink}"/>')
    # wires and packets: requests travel right on the upper wire, answers come back on the lower one
    svg.style("@keyframes go{to{transform:translateX(var(--d))}}")
    for x0, x1 in ((32, 50), (78, 96)):
        for ly in (15, 23):
            for lx in range(x0, x1, 2):
                svg.add(rect(*P(lx, ly), s, s, ink, ' opacity=".45"'))
        d = (x1 - x0 - 2) * s
        sx, sy = P(x0, 14)
        svg.add(rect(sx, sy, 3 * s, 3 * s, ink, f' style="--d:{d}px;animation:go 1.4s steps({x1 - x0 - 2}) infinite"'))
        sx, sy = P(x1 - 3, 22)
        svg.add(rect(sx, sy, 3 * s, 3 * s, ink, f' style="--d:{-d}px;animation:go 1.4s steps({x1 - x0 - 2}) .7s infinite"'))
    # bottom line alternates between the two rules of his MCP servers (both exactly 16 characters)
    lines = ["READS RUN FREELY", "WRITES ASK FIRST"]
    for k, line in enumerate(lines):
        d = "".join(glyph_path(ch, *P(i * 8, 52), s, 0) for i, ch in enumerate(line) if ch != " ")
        vals = "1;0" if k == 0 else "0;1"
        svg.add(f'<path d="{d}" fill="{ink}" opacity="{1 if k == 0 else 0}"><animate attributeName="opacity" '
                f'dur="5s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;.5" values="{vals}"/></path>')
    svg.text(x + mw / 2, y + mh - 8, "OLED 128x64 · I2C", "ps2p", 6, t["silk"], anchor="middle")
    return mw, mh


# ── hero ──────────────────────────────────────────────────────────────────────────────────────────
def hero(theme):
    W, H = 1000, 350
    svg = Svg(W, H, theme, f"{CFG['name']} ({CFG['handle']}), {CFG['role']}",
              f"{CFG['role']} in {CFG['place']}. A pixel-art development board: a character LCD types "
              + " / ".join(" ".join(p) for p in CFG["lcd"]) + ". A small OLED shows an AI agent, an MCP server and an "
              "API passing data: reads run freely, writes ask first.")
    t = svg.t
    svg.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:.15}}")
    svg.style("@keyframes txrx{0%,100%{opacity:1}20%{opacity:.2}35%{opacity:1}60%{opacity:.25}70%{opacity:1}}")
    svg.style("@keyframes flow{to{stroke-dashoffset:-64}}")
    board(svg, 8, 8, W - 16, H - 16)
    for i, p in enumerate(["M557 252H590V140H624", "M760 236V262"]):
        svg.add(f'<path d="{p}" fill="none" stroke="{t["trace"]}" stroke-width="8" stroke-linecap="square"/>')
        svg.add(f'<path d="{p}" fill="none" stroke="{t["hi"]}" stroke-width="8" stroke-dasharray="8 56" '
                f'style="animation:flow {1.6 + i * .4:.1f}s linear infinite"/>')
    handle = CFG["handle"].upper()
    svg.text(68, 98, handle, "ps2p", 44, t["edge"])
    svg.text(64, 94, handle, "ps2p", 44, t["silk"])
    svg.text(64, 130, CFG["role"].upper(), "ps2p", 14, t["pad"])
    svg.text(64, 160, CFG["place"].upper(), "vt", 24, t["silk"], extra=' opacity=".9"')
    char_lcd(svg, 64, 186, CFG["lcd"])
    oled(svg, 624, 40)
    for i, (color, label, anim) in enumerate([(t["led_g"], "PWR", ""), (t["led"], "L", "blink 1s steps(1) infinite"),
                                               ("#ffb02e", "TX", "txrx .9s linear infinite"),
                                               ("#ffb02e", "RX", "txrx 1.3s linear infinite")]):
        led(svg, 640 + i * 52, 270, color, label, anim)
    rx, ry = 868, 262
    svg.add(rect(rx, ry, 40, 40, "#8c8c8c") + rect(rx + 4, ry + 4, 32, 32, "#b5b5b5") + rect(rx + 12, ry + 12, 16, 16, "#2b2b2b"))
    svg.text(rx + 20, ry + 54, "RESET", "ps2p", 6, t["silk"], anchor="middle")
    return svg


# ── serial boot log + pinout ──────────────────────────────────────────────────────────────────────
def tab(svg, x, y, ref, label):
    """Silkscreen reference designator, like the J1 / U1 marks printed next to parts."""
    t = svg.t
    w = width(ref, "ps2p", 10) + 16
    svg.add(rect(x, y, w, 22, t["silk"]))
    svg.text(x + 8, y + 16, ref, "ps2p", 10, t["board"])
    svg.text(x + w + 10, y + 16, label, "ps2p", 10, t["silk"])


EMBEDDED = {"C / C++", "ESP32", "STM32", "Arduino", "Raspberry Pi", "PLC"}


def bench(theme):
    lv, pins = CFG["boot"], CFG["pinout"]
    W, H = 1000, 440
    core = [p for p, c in pins if c]
    svg = Svg(W, H, theme, "Boot log and pinout: the path so far and the tools I use",
              " ".join(f"{b['name']}: {b['line']}." + (f" {b['note']}." if b.get("note") else "") for b in lv)
              + " Tools. Core: " + ", ".join(core) + ". Also: " + ", ".join(p for p, c in pins if not c) + ".")
    t = svg.t
    svg.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}")
    svg.style("@keyframes scan{0%{transform:translateY(0)}100%{transform:translateY(var(--h))}}")
    board(svg, 8, 8, W - 16, H - 16)
    tab(svg, 64, 40, "J1", "SERIAL · 115200")
    tab(svg, 606, 40, "U3", f"PINOUT · {CFG['pinout_chip']}")
    # serial monitor
    wx, wy, ww, wh = 60, 80, 500, 296
    svg.add(rect(wx + 6, wy + 6, ww, wh, "#000", ' opacity=".3"') + rect(wx, wy, ww, wh, t["bezel"]))
    svg.add(rect(wx + 8, wy + 8, ww - 16, wh - 16, t["term"]))
    ink, dim, hot = t["term_ink"], t["term_dim"], t["term_hot"]
    fs, lh = 20, 36
    x0, y = wx + 24, wy + 44
    svg.text(x0, y, "> jbc-32 --boot", "vt", fs, dim)
    y += lh
    for b in lv:
        svg.text(x0, y, "[ OK ]", "vt", fs, ink)
        svg.add(sprite(SPRITES[b["sprite"]], {"#": ink, "+": hot}, x0 + 56, y - 19, 2))
        svg.text(x0 + 88, y, b["name"].upper(), "vt", fs, ink)
        svg.text(x0 + 178, y, b["line"], "vt", fs, dim)
        y += lh
        if b.get("note"):
            svg.text(x0 + 178, y, "+ " + b["note"], "vt", fs, hot)
            y += lh
    svg.text(x0, y, CFG["agents_note"].replace("//", ">"), "vt", fs, dim)
    cx = x0 + width(CFG["agents_note"].replace("//", ">") + " ", "vt", fs)
    svg.add(rect(cx, y - 17, 10, 19, ink, ' style="animation:blink 1s steps(1) infinite"'))
    # pinout: DIP-28, pin 1 top left, numbering down the left and up the right
    half = len(pins) // 2
    fs2, pitch, body_w = 10, 20, 56
    ccx = 770
    bx, by = ccx - body_w / 2, 80
    bh = half * pitch + 16
    svg.add(rect(bx + 5, by + 5, body_w, bh, "#000", ' opacity=".3"') + rect(bx, by, body_w, bh, t["chip"]))
    svg.add(rect(ccx - 10, by, 20, 8, t["board"]) + rect(bx + 8, by + 14, 6, 6, t["chip_hi"]))
    for i, ch in enumerate(CFG["pinout_chip"]):
        svg.text(ccx, by + 52 + i * 26, ch, "ps2p", 12, t["silk"], anchor="middle")
    colors = {"core": t["led"], "embedded": t["pad"], "stack": t["silk"]}
    for side in (0, 1):
        for k in range(half):
            idx = k if side == 0 else len(pins) - 1 - k
            name, is_core = pins[idx]
            kd = "core" if is_core else ("embedded" if name in EMBEDDED else "stack")
            y = by + 8 + k * pitch + pitch / 2
            px = bx - 14 if side == 0 else bx + body_w
            svg.add(rect(px, y - 3, 14, 6, t["pad"]))
            lead = px - 12 if side == 0 else px + 14
            svg.add(rect(lead, y - 1, 12, 2, t["silk"]))
            w = width(name, "ps2p", fs2) + 10
            h = fs2 + 6
            gx = lead - w if side == 0 else lead + 12
            if kd == "core":
                svg.add(rect(gx, y - h / 2, w, h, colors[kd]))
                svg.text(gx + 5, y + fs2 / 2, name, "ps2p", fs2, "#fff")
            else:
                svg.add(f'<rect x="{gx:.0f}" y="{y - h / 2:.0f}" width="{w:.0f}" height="{h:.0f}" fill="none" '
                        f'stroke="{colors[kd]}" stroke-width="2"/>')
                svg.text(gx + 5, y + fs2 / 2, name, "ps2p", fs2, colors[kd])
    sh = (half - 1) * pitch
    svg.add(f'<rect x="{bx - 14:.0f}" y="{by + 8 + pitch / 2 - 3:.0f}" width="14" height="6" fill="#fff" opacity=".85" '
            f'style="--h:{sh}px;animation:scan {half * .35:.1f}s steps({half - 1}) infinite"/>')
    # legend
    items = [("core", "CORE"), ("stack", "STACK"), ("embedded", "EMBEDDED")]
    total = sum(18 + width(lbl, "ps2p", 8) for _, lbl in items) + 24 * (len(items) - 1)
    lx, ly = ccx - total / 2, H - 42
    for kd, lbl in items:
        if kd == "core":
            svg.add(rect(lx, ly - 9, 12, 10, colors[kd]))
        else:
            svg.add(f'<rect x="{lx:.0f}" y="{ly - 9}" width="12" height="10" fill="none" stroke="{colors[kd]}" stroke-width="2"/>')
        svg.text(lx + 18, ly, lbl, "ps2p", 8, t["silk"])
        lx += 18 + width(lbl, "ps2p", 8) + 24
    return svg


# ── build ─────────────────────────────────────────────────────────────────────────────────────────
PANELS = {"hero": hero, "bench": bench}


def main():
    OUT.mkdir(exist_ok=True)
    only = sys.argv[1:] or list(PANELS)
    for name in only:
        for theme in ("light", "dark"):
            svg = PANELS[name](theme)
            fn = OUT / f"{name}-{theme}.svg"
            fn.write_text(svg.render(), encoding="utf-8")
            print(f"{fn.relative_to(ROOT)}  {fn.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
