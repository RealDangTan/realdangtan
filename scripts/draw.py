"""Every picture on the profile, drawn as plain SVG. No dependencies."""
import base64
import datetime as dt
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).parent
FONTS = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
ICONS = json.loads((HERE / "icons.json").read_text(encoding="utf-8"))
ME = "data:image/jpeg;base64," + base64.b64encode((HERE / "me.jpg").read_bytes()).decode()

INK, WHITE, RED, BLUE, YELLOW = "#1d2140", "#fff", "#f0443a", "#2864f0", "#ffd21f"
THEME = {
    "light": dict(board=YELLOW, plus=INK, plus_o=.09, name=INK, tag=INK, slot="rgba(29,33,64,.34)", fill="rgba(29,33,64,.06)",
                  flat="#ffe67d", flat_side="#dfb200", ramp=["#a9c8ff", "#6c9cff", "#2864f0", "#1a3fae"]),
    "dark": dict(board="#2b3166", plus=WHITE, plus_o=.08, name=YELLOW, tag=WHITE, slot="rgba(255,255,255,.34)", fill="rgba(255,255,255,.05)",
                 flat="#414a92", flat_side="#1d2250", ramp=["#97874a", "#c4a63a", "#e8c02c", "#ffd935"]),
}


# ---------- text as outlines, so it looks the same on every machine ----------
def width(s, font, size):
    f = FONTS[font]
    return sum(f["glyphs"].get(c, f["glyphs"]["?"])[0] for c in s) * size / f["upm"]


def text(s, font, size, x, y, fill, anchor="start", extra=""):
    f = FONTS[font]
    k = size / f["upm"]
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, font, size)
    d = ""
    for c in s:
        adv, path = f["glyphs"].get(c, f["glyphs"]["?"])
        for cmd, nums in re.findall(r"([MLQCZ])([^MLQCZ]*)", path):
            n = [int(v) for v in nums.split()]
            d += cmd + " ".join(f"{n[i] * k + x:.1f} {y - n[i + 1] * k:.1f}" for i in range(0, len(n), 2))
        x += adv * k
    return f'<path fill="{fill}" {extra} d="{d}"/>'


def shade(color, k):
    c = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, round(v * k))):02x}" for v in c)


# ---------- card art: each function fills a w x h box ----------
def fit(w, h, bg, inner):
    s = min(w / 106, h / 110)
    return f'<rect width="{w}" height="{h}" fill="{bg}"/><g transform="translate({(w - 106 * s) / 2:.1f} {(h - 110 * s) / 2:.1f}) scale({s:.3f})">{inner}</g>'


BOLT = ("M29.5 19.1Q34 8 46 8L62 8Q74 8 69.9 19.3L69.1 21.7Q65 33 76 34.4L78 34.6Q89 36 82.1 45.8L56.9 81.2"
        "Q50 91 44 90.5L43 90.5Q37 90 40.7 79L41.3 77Q45 66 33.1 64.6L23.9 63.4Q12 62 16.5 50.9Z")


def blitz(w, h):
    s = h / 112
    return (f'<rect width="{w}" height="{h}" fill="{BLUE}"/><circle cx="{w * .78:.1f}" cy="{h * .3:.1f}" r="{h * .55:.1f}" fill="#4a7dff"/>'
            f'<g transform="translate({w / 2} {h * .5}) scale({s:.3f}) translate(-49 -50)"><path d="{BOLT}" fill="#e0a800" transform="translate(0 6)"/>'
            f'<path d="{BOLT}" fill="{YELLOW}"/><path d="M38 15h22" stroke="#fff3b8" stroke-width="5" stroke-linecap="round"/>'
            '<g class="blink"><ellipse cx="42.5" cy="46" rx="4.6" ry="7.8" fill="#23284a"/><ellipse cx="59.5" cy="46" rx="4.6" ry="7.8" fill="#23284a"/>'
            '<circle cx="44" cy="43" r="1.7" fill="#fff"/><circle cx="61" cy="43" r="1.7" fill="#fff"/></g></g>')


def flow(w, h):
    bars = "".join(f'<rect class="wave b{i}" x="{x}" y="{y}" width="49" height="{n}" rx="18" fill="#ffe23d"/>'
                   for i, (x, y, n) in enumerate(((79, -50, 95), (152, -145, 189), (220, -45, 190), (292, -45, 95))))
    s = min(w, h) * .92 / 330
    return (f'<rect width="{w}" height="{h}" fill="#0b4a3b"/><circle cx="{w * .2:.1f}" cy="{h * .16:.1f}" r="{h * .5:.1f}" fill="#12614f"/>'
            f'<g transform="translate({w / 2:.1f} {h / 2:.1f}) scale({s:.3f}) skewX(-13.5) translate(-210 0)">{bars}</g>')


def nest(w, h):
    s = h * .72 / 100
    dots = "".join(f'<rect x="{px * w:.1f}" y="{py * h:.1f}" width="4" height="4" fill="{c}"/>' for px, py, c in (
        (.1, .2, "#e3c97e"), (.2, .12, "#7db36c"), (.86, .2, "#e3c97e"), (.9, .4, "#7db36c"), (.12, .8, "#e07b62"), (.84, .86, "#e3c97e")))
    return (f'<rect width="{w}" height="{h}" fill="#14170f"/>{dots}<g transform="translate({w / 2 - 50 * s:.1f} {h / 2 - 50 * s:.1f}) scale({s:.3f})">'
            '<path fill="#e07b62" d="M74 56C80 52 88 50 92 50Q97 51 95 56C92 74 78 90 59 94C68 82 74 70 74 56Z"/>'
            '<path fill="#7db36c" d="M53 8Q56 5 60 8C78 34 78 66 60 92L57 92C34 66 32 34 53 8Z"/>'
            '<path fill="#e2b93f" d="M6 43Q5 40 10 40.5C34 42 58 66 60 90Q60 94 56 94C32 92 10 68 6 43Z"/></g>')


def versai(w, h):
    def node(x, y, c):
        return (f'<g transform="translate({x} {y})"><rect width="38" height="28" rx="6" fill="#fff" stroke="#7c3aed" stroke-width="2.5"/>'
                f'<path d="M8 11h22M8 18h14" stroke="{c}" stroke-width="3.4" stroke-linecap="round"/></g>')
    return fit(w, h, "#e6d8ff", '<path d="M27 42C27 62 53 50 53 70M79 42C79 62 53 50 53 70" stroke="#7c3aed" stroke-width="3" fill="none"/>'
               + node(8, 14, "#b79bf0") + node(60, 14, "#b79bf0") + node(34, 70, "#7c3aed")
               + '<g class="pulse"><circle cx="53" cy="70" r="4.6" fill="#7c3aed"/></g>')


def studio(w, h):
    bars = "".join(f'<rect class="bar b{i % 4}" x="{14 + i * 11.6:.1f}" y="{92 - b}" width="7.6" height="{b}" rx="3.8" fill="#fff"/>'
                   for i, b in enumerate((14, 26, 18, 32, 20, 28, 12)))
    return fit(w, h, "#ff7a59", f'<circle cx="53" cy="34" r="20" fill="{INK}"/><path d="M47.5 25.5Q47.5 22.5 50 24L63 32Q65.5 34 63 36L50 44Q47.5 45.5 47.5 42.5Z" fill="#fff"/>{bars}')


def koreader(w, h):
    return fit(w, h, "#4cc98a", f'<rect x="21" y="7" width="64" height="94" rx="8" fill="{INK}"/><rect x="27" y="13" width="52" height="74" rx="2" fill="#f1efe6"/>'
               '<path d="M33 24h26M33 62h38M33 70h30M33 78h36" stroke="#a5a69c" stroke-width="3.2" stroke-linecap="round"/>'
               f'<rect class="hl" x="31" y="33" width="44" height="20" rx="3" fill="{YELLOW}"/><path d="M35 39.5h34M35 47h24" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>'
               f'<path class="ribbon" d="M64 13h10v20l-5-4.5-5 4.5z" fill="{RED}"/>')


def word(w, h):
    return fit(w, h, "#7c5cf0", f'<rect x="26" y="6" width="54" height="98" rx="9" fill="#fff" stroke="{INK}" stroke-width="3"/><rect x="32" y="16" width="42" height="34" rx="5" fill="{YELLOW}"/>'
               + text("Aa", "body", 24, 53, 42, INK, "middle")
               + f'<path class="l1" d="M34 62h38" stroke="{INK}" stroke-width="4" stroke-linecap="round"/><path class="l2" d="M34 73h30" stroke="#b9b3d6" stroke-width="4" stroke-linecap="round"/>'
               '<path class="l3" d="M34 84h34" stroke="#b9b3d6" stroke-width="4" stroke-linecap="round"/>')


def pptx(w, h):
    def slide(x, y, t, c, cls):
        return (f'<g transform="translate({x} {y})"><g class="{cls}"><rect width="62" height="42" rx="6" fill="#fff" stroke="{INK}" stroke-width="3"/><rect x="6" y="6" width="22" height="18" rx="4" fill="{c}"/>'
                + text(t, "body", 13, 17, 19.5, WHITE, "middle") + '<path d="M34 11h20M34 19h14M8 32h44" stroke="#b9bccf" stroke-width="3.2" stroke-linecap="round"/></g></g>')
    return fit(w, h, "#ffb21f", slide(8, 10, "VI", "#e0342b", "sA") + slide(36, 58, "EN", BLUE, "sB")
               + f'<path d="M80 26Q92 28 90 46M84.5 41l5.5 7 6.5-6" stroke="{INK}" stroke-width="3.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def me(w, h):
    m = max(w, h)
    return f'<rect width="{w}" height="{h}" fill="#6fa3a8"/><image href="{ME}" x="{(w - m) / 2:.1f}" y="{(h - m) / 2:.1f}" width="{m}" height="{m}"/>'


def you(w, h):
    return (f'<rect width="{w}" height="{h}" fill="#7cd0ff"/><circle cx="{w / 2}" cy="{h * .4:.1f}" r="{h * .2:.1f}" fill="{INK}"/>'
            f'<path d="M{w * .16:.1f} {h}Q{w * .18:.1f} {h * .66:.1f} {w / 2} {h * .66:.1f}T{w * .84:.1f} {h}Z" fill="{INK}"/>'
            f'<circle cx="{w * .43:.1f}" cy="{h * .39:.1f}" r="3" fill="#fff"/><circle cx="{w * .57:.1f}" cy="{h * .39:.1f}" r="3" fill="#fff"/>')


POP = ["#ff7a59", "#2864f0", "#4cc98a", "#7c5cf0", "#f0443a", "#0fa3b1"]
SOFT = ["#ffb48a", "#a9e2c3", "#b4e2ff", "#d6caff", "#ffcbe0", "#ffe08a"]


def letter(name):
    """Art for any product without a drawing of its own."""
    c = POP[sum(map(ord, name)) % len(POP)]
    return lambda w, h: (f'<rect width="{w}" height="{h}" fill="{c}"/><circle cx="{w * .8:.1f}" cy="{h * .22:.1f}" r="{h * .42:.1f}" fill="#fff" fill-opacity=".16"/>'
                         + text(name[0].upper(), "title", h * .74, w / 2, h * .76, WHITE, "middle"))


def number(value, unit, color):
    def art(w, h):
        size = h * .5
        while width(value, "title", size) > w - 14:
            size -= 1
        return (f'<rect width="{w}" height="{h}" fill="{color}"/>' + text(value, "title", size, w / 2, h * (.6 if unit else .68), WHITE, "middle")
                + (text(unit, "body", 13.5, w / 2, h * .84, WHITE, "middle") if unit else ""))
    return art


PRODUCTS = {"BlitzBlitz": blitz, "BlitzFlow": flow, "Happynest": nest, "VersAI": versai, "Social Studio": studio,
            "KOReader patch": koreader, "Word of the Day": word, "PPTX Translator": pptx}
SKILLS = {"Rust": ("#ffb48a", "rust", INK), "LangGraph": ("#a9e2c3", "langgraph", INK), "React Flow": ("#b4e2ff", "react", "#0b6fa8"),
          "Remotion": ("#d6caff", None, "#3d2fd1"), "Lua": ("#ffcbe0", "lua", "#2c2d72"),
          "TinyASR": ("#ffcbe0", None, "#0b4a3b")}


def product(name):
    return PRODUCTS.get(name) or letter(name)


def skill(name):
    slug = re.sub(r"[^a-z0-9]", "", name.lower().replace(".js", "dotjs"))
    bg, icon, fill = SKILLS.get(name, (SOFT[sum(map(ord, name)) % len(SOFT)], slug, INK))

    def art(w, h):
        s = min(w, h) * .62 / 24
        if icon in ICONS:
            inner = f'<path d="{ICONS[icon]}" fill="{fill}"/>'
        elif name == "Remotion":
            inner = (f'<path d="M4 4.5Q4 1.5 6.8 3L20 10.3Q22.5 12 20 13.7L6.8 21Q4 22.5 4 19.5Z" fill="{fill}"/>'
                     f'<path d="M8 8.5Q8 7 9.4 7.8L15.8 11.3Q17 12 15.8 12.7L9.4 16.2Q8 17 8 15.5Z" fill="{bg}"/>')
        elif name == "TinyASR":
            inner = (f'<rect x="8" y="1" width="8" height="13.5" rx="4" fill="{fill}"/>'
                     f'<path d="M4.5 11.5a7.5 7.5 0 0 0 15 0M12 19v3.5M8 22.5h8" stroke="{fill}" stroke-width="2.4" stroke-linecap="round" fill="none"/>')
        else:
            inner = text(name[0].upper(), "title", 24, 12, 20, fill, "middle")
        return f'<rect width="{w}" height="{h}" fill="{bg}"/><g transform="translate({w / 2 - 12 * s:.1f} {h / 2 - 12 * s:.1f}) scale({s:.3f})">{inner}</g>'
    return art


# ---------- pieces ----------
_n = 0


def card(w, h, label, art, size=14, hd=28, r=11, shadow="rgba(0,0,0,.28)"):
    global _n
    _n += 1
    m = 6
    aw, ah = w - 2 * m, h - hd - m
    while width(label, "body", size) > w - 14:
        size -= .25
    return (f'<rect y="5" width="{w}" height="{h}" rx="{r}" fill="{shadow}"/><rect width="{w}" height="{h}" rx="{r}" fill="#fff" stroke="{INK}" stroke-width="3"/>'
            + text(label, "body", size, w / 2, hd / 2 + size * .37 + .6, INK, "middle")
            + f'<clipPath id="c{_n}"><rect width="{aw}" height="{ah}" rx="{r - 5}"/></clipPath><g transform="translate({m} {hd})"><g clip-path="url(#c{_n})">{art(aw, ah)}</g>'
            f'<rect width="{aw}" height="{ah}" rx="{r - 5}" fill="none" stroke="{INK}" stroke-width="2"/></g>')


def table(W, H, t):
    """The card table everything sits on. Close it with </g>."""
    return (f'<defs><pattern id="p" width="44" height="44" patternUnits="userSpaceOnUse"><path d="M22 16v12M16 22h12" stroke="{t["plus"]}" stroke-opacity="{t["plus_o"]}" stroke-width="3" stroke-linecap="round"/></pattern>'
            f'<clipPath id="b"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs><g clip-path="url(#b)"><rect width="{W}" height="{H}" fill="{t["board"]}"/><rect width="{W}" height="{H}" fill="url(#p)"/>')


IDLE = """
.blink{animation:bl 4.2s infinite;transform-box:fill-box;transform-origin:center}@keyframes bl{0%,93%,100%{transform:none}96%{transform:scaleY(.1)}}
.bar{animation:ba 1s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom}@keyframes ba{0%,100%{transform:scaleY(1)}50%{transform:scaleY(.45)}}
.wave{animation:wa 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}@keyframes wa{0%,100%{transform:none}50%{transform:scaleY(.62)}}
.b1{animation-delay:-.25s}.b2{animation-delay:-.5s}.b3{animation-delay:-.75s}
.pulse{animation:pu 2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}@keyframes pu{50%{transform:scale(1.7)}}
.hl{animation:hl 4s -1.6s infinite;transform-box:fill-box;transform-origin:left}@keyframes hl{0%,8%{transform:scaleX(0)}28%,100%{transform:none}}
.ribbon{animation:rb 4s -2.1s infinite;transform-box:fill-box;transform-origin:top}@keyframes rb{0%,32%{transform:scaleY(0)}42%{transform:scaleY(1.25)}48%,100%{transform:none}}
.l1,.l2,.l3{animation:ln 4s -2s infinite;transform-box:fill-box;transform-origin:left}.l2{animation-delay:-1.75s}.l3{animation-delay:-1.5s}@keyframes ln{0%,6%{transform:scaleX(0)}22%,100%{transform:none}}
.sA,.sB{animation:sw 4s ease-in-out infinite}.sB{animation-delay:-2s}@keyframes sw{0%,40%,100%{transform:none}20%{transform:translateY(-5px)}}
"""
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(W, H, label, css, body):
    label = label.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    out = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}"><style>{css}{STILL}</style>{body}</svg>'
    return re.sub(r"\n\s*", "", out)


# ---------- the header: a skill lands on "me" and a product comes out ----------
def hero(cfg, theme, mobile):
    t, pairs = THEME[theme], cfg["cards"][:5]
    n, T, start, step = len(pairs), 16.0, .6, 1.9
    tilt = lambda i: (i - (n - 1) / 2) * 2.5
    dip = lambda i: abs(i - (n - 1) / 2) * 3
    if mobile:
        W, H, M = 400, 548, (24, 114, 108, 142)
        P = [(24 + (i + 1) % 3 * 122, 114 + (i + 1) // 3 * 164, 108, 142) for i in range(n)]
        S = [(20 + i * 70.5 + (5 - n) * 35, 462, 78, 96) for i in range(n)]
        head = text(cfg["name"], "title", 50, 22, 66, t["name"]) + text(cfg["tagline"], "body", 18, 24, 94, t["tag"])
        bar, off, ls, ps, ms = (24, 263, 108, 8), (16, 32), 12.5, 13.5, 15
    else:
        W, H, M = 880, 436, (40, 124, 136, 178)
        P = [(206 + i * 129, 134, 118, 158) for i in range(n)]
        S = [(212 + i * 127, 338, 106, 120) for i in range(n)]
        head = text(cfg["name"], "title", 60, 38, 86, t["name"]) + text(cfg["tagline"], "body", 22, 840, 80, t["tag"], "end")
        bar, off, ls, ps, ms = (40, 314, 136, 11), (16, 34), 14, 14.5, 16
    css = []

    def keys(name, frames):
        s, last = f"@keyframes {name}{{", None
        for at, props, ease in frames:
            pc = round(at / T * 100, 2)
            if last is not None and pc <= last:
                pc = round(last + .01, 2)
            last = pc
            s += f"{pc}%{{{props}" + (f";animation-timing-function:{ease}" if ease else "") + "}"
        css.append(s + "}")

    def tr(x=0, y=0, r=0, s=1):
        return f"transform:translate({x:.1f}px,{y:.1f}px) rotate({r}deg) scale({s})"

    glide, fall = "cubic-bezier(.45,0,.2,1)", "cubic-bezier(.5,0,.9,.6)"
    mx, my, mw, mh = M
    cx, cy = mx + mw / 2, my + mh / 2
    slots = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="11" fill="{t["fill"]}" stroke="{t["slot"]}" stroke-width="2.5" stroke-dasharray="7 7"/>' for x, y, w, h in P)
    prods = hand = sparks = ""
    nudge, fill, show = [(0, tr(), "")], [(0, "transform:scaleX(0)", "")], [(0, "opacity:0", "")]
    for i, pair in enumerate(pairs):
        s = start + i * step
        x, y, w, h = P[i]
        dx, dy, out = cx - (x + w / 2), cy - (y + h / 2), s + 1.28
        keys(f"p{i}", [(0, "opacity:0;" + tr(dx, dy, -8, .4), ""), (out - .02, "opacity:0;" + tr(dx, dy, -8, .4), ""), (out, "opacity:1;" + tr(dx, dy, -8, .4), glide),
                       (out + .4, "opacity:1;" + tr(dx * .02, -14, 3, 1.08), "cubic-bezier(.4,0,.6,1)"), (out + .56, "opacity:1;" + tr(0, 3, 0, .97), "ease-out"), (out + .7, "opacity:1;" + tr(), ""),
                       (15 + i * .07, "opacity:1;" + tr(), fall), (15.3 + i * .07, "opacity:0;" + tr(0, 26, 6, .7), ""), (T, "opacity:0;" + tr(dx, dy, -8, .4), "")])
        prods += f'<g transform="translate({x} {y})"><g class="m" style="animation-name:p{i}">{card(w, h, pair["product"], product(pair["product"]), ps)}</g></g>'
        x, y, w, h = S[i]
        y += dip(i)
        dx, dy, rest = mx + off[0] - x, my + off[1] - y, tr(0, 0, tilt(i))
        keys(f"s{i}", [(0, rest, ""), (s, rest, "ease-out"), (s + .16, tr(0, -34, 0, 1.06), glide), (s + .5, tr(dx, dy - 12, -3, 1.08), "ease-in"), (s + .58, tr(dx, dy, -3), ""),
                       (s + 1.36, tr(dx, dy, -3), glide), (s + 1.72, tr(0, -6, tilt(i)), "ease-in-out"), (s + 1.84, rest, ""), (T, rest, "")])
        hand += f'<g transform="translate({x} {y})"><g class="m" style="animation-name:s{i};transform:rotate({tilt(i)}deg)">{card(w, h, pair["skill"], skill(pair["skill"]), ls, 26)}</g></g>'
        nudge += [(s + .52, tr(), "ease-out"), (s + .6, tr(0, 3, 0, .96), "ease-out"), (s + .75, tr(), ""), (s + 1.24, tr(), "ease-out"), (s + 1.32, tr(0, 0, -3, 1.05), "ease-in-out"), (s + 1.5, tr(), "")]
        fill += [(s + .58, "transform:scaleX(0)", "cubic-bezier(.3,.1,.4,1)"), (s + 1.26, "transform:scaleX(1)", ""), (s + 1.5, "transform:scaleX(1)", ""), (s + 1.52, "transform:scaleX(0)", "")]
        show += [(s + .54, "opacity:0", ""), (s + .58, "opacity:1", ""), (s + 1.36, "opacity:1", ""), (s + 1.46, "opacity:0", "")]
    keys("me", nudge + [(T, tr(), "")])
    keys("bf", fill + [(T, "transform:scaleX(0)", "")])
    keys("bo", show + [(T, "opacity:0", "")])
    for j, c in enumerate([RED, BLUE, "#4cc98a", WHITE, "#7c5cf0", "#ff7a59", WHITE, BLUE]):
        a, R = math.radians(j * 45 + 12), mw * .86
        ex, ey = math.cos(a) * R, math.sin(a) * R * 1.05
        fr = [(0, "opacity:0;" + tr(), "")]
        for i in range(n):
            s = start + i * step + 1.26
            fr += [(s, "opacity:0;" + tr(ex * .45, ey * .45, 0, .4), ""), (s + .03, "opacity:1;" + tr(ex * .5, ey * .5, 0, .5), "cubic-bezier(.1,.7,.3,1)"),
                   (s + .36, "opacity:1;" + tr(ex, ey, 90), ""), (s + .52, "opacity:0;" + tr(ex * 1.08, ey * 1.08, 120, .4), "")]
        keys(f"q{j}", fr + [(T, "opacity:0;" + tr(), "")])
        sparks += f'<g transform="translate({cx} {cy})"><path class="m o" style="animation-name:q{j}" d="M0-7V7M-7 0H7" stroke="{c}" stroke-width="5" stroke-linecap="round"/></g>'
    bx, by, bw, bh = bar
    progress = (f'<g class="o" style="animation-name:bo"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="{bh / 2}" fill="#fff" stroke="{INK}" stroke-width="2.5"/>'
                f'<rect class="x" style="animation-name:bf" x="{bx + 3}" y="{by + 3}" width="{bw - 6}" height="{bh - 6}" rx="{(bh - 6) / 2}" fill="{RED}"/></g>')
    mine = f'<g transform="translate({mx} {my})"><g class="m" style="animation-name:me">{card(mw, mh, "me", me, ms, 30)}</g></g>'
    base = (f".m,.o,.x{{animation-duration:{T}s;animation-iteration-count:infinite;animation-timing-function:linear;animation-delay:-13.6s}}.m{{transform-box:fill-box;transform-origin:center}}"
            ".x{transform-box:fill-box;transform-origin:left}.o{opacity:0}")
    label = f'{cfg["name"]}. {cfg["tagline"]}. ' + ", ".join(f'{p["skill"]} makes {p["product"]}' for p in pairs) + "."
    return svg(W, H, label, base + IDLE + "".join(css), table(W, H, t) + head + slots + prods + sparks + mine + hand + progress + "</g>")


# ---------- the activity board: one tile per day, taller on busier days ----------
def activity(d, theme, mobile):
    t = THEME[theme]
    if mobile:
        W, H, weeks, a, b, x0, y0, tall = 400, 604, 13, 17.4, 8, 26, 334, 96
    else:
        W, H, weeks, a, b, x0, y0, tall = 880, 516, 26, 21.4, 9.6, 48, 388, 116
    today = d["today"]
    first = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 7 * (weeks - 1))
    at = lambda w, k: (x0 + (w + k) * a, y0 - w * b + k * b)
    cells = [(w, k, first + dt.timedelta(days=w * 7 + k)) for w in range(weeks) for k in range(7)]
    cells = [(w, k, day, d["days"].get(day, 0)) for w, k, day in cells if day <= today]
    top = max([c[3] for c in cells] + [8])
    pt = lambda *p: " ".join(f"{v:.1f}" for v in p)

    def block(x, y, h, g=1.1):
        """Top, left and right faces of one tile. (x, y) is its left corner on the table."""
        l, r, u, v = x + g, x + 2 * a - g, y - b + g * .5, y + b - g * .5
        return (f"M{pt(l, y - h)}L{pt(x + a, u - h)}L{pt(r, y - h)}L{pt(x + a, v - h)}Z",
                f"M{pt(l, y - h)}L{pt(x + a, v - h)}L{pt(x + a, v)}L{pt(l, y)}Z",
                f"M{pt(r, y - h)}L{pt(x + a, v - h)}L{pt(x + a, v)}L{pt(r, y)}Z")

    flat = [block(*at(w, k), 4) for w, k, _, c in cells if not c]
    body = f'<path d="{"".join(f[1] + f[2] for f in flat)}" fill="{t["flat_side"]}"/><path d="{"".join(f[0] for f in flat)}" fill="{t["flat"]}"/>'
    big, line2 = f'{d["total"]:,}', f'{d["noun"]} in the last 12 months'
    size, small_size, tx = (74, 19, 22) if mobile else (92, 21, 38)
    head_x, head_y = tx + max(width(big, "title", size), width(line2, "body", small_size)) + 14, size + 56
    peak = max(cells, key=lambda c: c[3])
    flag = ""
    for w, k, day, c in sorted((c for c in cells if c[3]), key=lambda c: (c[1] - c[0], c[1])):
        color = t["ramp"][0 if c < 3 else 1 if c < 7 else 2 if c < 16 else 3]
        h = 9 + tall * math.sqrt(c / top)
        x, y = at(w, k)
        up, left, right = block(x, y, h, .8)
        line = f'stroke="{INK}" stroke-width="1.4" stroke-linejoin="round"'
        body += (f'<g class="t" style="animation-delay:{1 + w * .07:.2f}s"><path d="{left}" fill="{shade(color, .82)}" {line}/>'
                 f'<path d="{right}" fill="{shade(color, .66)}" {line}/><path d="{up}" fill="{color}" {line}/></g>')
        if (w, k) == (peak[0], peak[1]):
            msg = f'{c} on {day.day} {day:%b}'
            fw = width(msg, "body", 15) + 22
            fx = max(14, min(W - fw - 14, x + a - fw / 2))
            fy = y - h - b - 40
            if fy < head_y and fx < head_x:  # would cover the headline
                fx = head_x
            tip = max(fx + 18, min(fx + fw - 18, x + a))
            flag = (f'<g class="f"><path d="M{tip - 6:.1f} {fy + 27:.1f}h12l-6 9z" fill="{INK}"/><rect x="{fx:.1f}" y="{fy:.1f}" width="{fw:.1f}" height="28" rx="14" fill="#fff" stroke="{INK}" stroke-width="2.5"/>'
                    + text(msg, "body", 15, fx + fw / 2, fy + 19.5, INK, "middle") + "</g>")
    months, seen = "", None
    for w in range(weeks):
        day = first + dt.timedelta(days=7 * w + 6)
        if day.month != seen and w < weeks - 1:
            if w >= 2:
                x, y = at(w, 7)
                months += text(f"{day:%b}", "body", 14, x + a * .5, y + 17, t["tag"], extra='opacity=".75"')
            seen = day.month
    head = text(big, "title", size, tx, size + 14, t["name"]) + text(line2, "body", small_size, tx + 2, size + 46, t["tag"])
    cw, ch, gap = (112, 128, 14) if not mobile else (108, 124, 14)
    sx, sy = (W - 38 - 3 * cw - 2 * gap, H - ch - 32) if not mobile else (24, H - ch - 28)
    stats = "".join(f'<g transform="translate({sx + i * (cw + gap)} {sy})">{card(cw, ch, l, number(v, u, c), 14.5)}</g>'
                    for i, ((l, v, u), c) in enumerate(zip(d["stats"], (RED, BLUE, "#7c5cf0"))))
    head += text("One tile is one day. Taller means more.", "body", 15, tx + 2, sy - 16 if mobile else H - 34, t["tag"], extra='opacity=".8"')
    css = (".t{animation:up 14s infinite;transform-box:fill-box;transform-origin:50% 100%}"
           "@keyframes up{0%{transform:none;animation-timing-function:ease-in}2%{transform:scaleY(.04);animation-timing-function:cubic-bezier(.2,.8,.3,1)}6%{transform:scaleY(1.07)}8%,100%{transform:none}}"
           ".f{animation:fl 3s ease-in-out infinite}@keyframes fl{50%{transform:translateY(-4px)}}")
    label = f'{big} {d["noun"]} in the last 12 months. Busiest day: {peak[3]} on {peak[2]:%d %b %Y}. ' + ", ".join(f"{l}: {v} {u}".strip() for l, v, u in d["stats"]) + "."
    return svg(W, H, label, css, table(W, H, t) + head + body + months + stats + flag + "</g>")


# ---------- languages and hours ----------
def habits(d, mobile):
    cw, ch, gap = (428, 272, 16) if not mobile else (392, 262, 16)
    W, H = (880, ch + 12) if not mobile else (400, 2 * ch + gap + 12)
    shadow = "rgba(110,118,129,.55)"

    def languages(w, h):
        rows = d["languages"][:5]
        out, top = f'<rect width="{w}" height="{h}" fill="#e8f0ff"/>', rows[0][1] if rows else 1
        lh = (h - 24) / max(len(rows), 1)
        name_w = max([width(n, "body", 16) for n, _ in rows] + [0]) + 18 + 14
        room = w - name_w - 74
        for i, (n, share) in enumerate(rows):
            y = 12 + lh * i + lh / 2
            bw = max(8, room * share / top)
            pct = f"{share:.0f}%" if share >= 1 else "<1%"
            out += (text(n, "body", 16, 18, y + 6, INK) + f'<path class="g" style="animation-delay:{1 + i * .12:.2f}s" d="M{name_w:.1f} {y - 9:.1f}h{bw - 5:.1f}q5 0 5 5v8q0 5-5 5h-{bw - 5:.1f}z" fill="{BLUE}"/>'
                    + text(pct, "body", 16, name_w + bw + 9, y + 6, INK))
        return out

    def hours(w, h):
        v, top = d["hours"], max(d["hours"] + [1])
        best = v.index(max(v))
        clock = lambda x: {0: "midnight", 12: "noon"}.get(x % 24, f'{x % 12 or 12} {"am" if x % 24 < 12 else "pm"}')
        out = f'<rect width="{w}" height="{h}" fill="#fff4cc"/>' + text(f"Busiest around {clock(best)}", "body", 16, 18, 28, INK)
        bw, base, room = (w - 36) / 24, h - 32, h - 32 - 48
        for i, n in enumerate(v):
            bh = max(3, room * n / top)
            r = min(4, bh)
            out += (f'<path class="u" style="animation-delay:{1 + i * .05:.2f}s" d="M{18 + i * bw + 1:.1f} {base}v-{bh - r:.1f}q0-{r} {r}-{r}h{bw - 2 - 2 * r:.1f}q{r} 0 {r} {r}v{bh - r:.1f}z" '
                    f'fill="{RED if i == best else INK}"/>')
        out += "".join(text(clock(i), "body", 13, 19 if i == 0 else 18 + (i + .5) * bw, h - 11, INK, "start" if i == 0 else "middle", 'opacity=".8"') for i in (0, 6, 12, 18))
        return out

    one = card(cw, ch, "Languages, past 12 months", languages, 17, 40, 16, shadow)
    two = card(cw, ch, f'When commits happen, {d["place"]} time', hours, 17, 40, 16, shadow)
    at = (4 + cw + gap, 3) if not mobile else (4, 3 + ch + gap)
    css = (".g{animation:gr 14s infinite;transform-box:fill-box;transform-origin:left}@keyframes gr{0%{transform:none;animation-timing-function:ease-in}2%{transform:scaleX(.03);animation-timing-function:cubic-bezier(.2,.8,.3,1)}8%,100%{transform:none}}"
           ".u{animation:gu 14s infinite;transform-box:fill-box;transform-origin:bottom}@keyframes gu{0%{transform:none;animation-timing-function:ease-in}2%{transform:scaleY(.04);animation-timing-function:cubic-bezier(.2,.8,.3,1)}8%,100%{transform:none}}")
    label = "Languages: " + ", ".join(f"{n} {s:.0f}%" for n, s in d["languages"][:5]) + f'. Commits by hour of the day, busiest hour {d["hours"].index(max(d["hours"]))}:00.'
    return svg(W, H, label, css, f'<g transform="translate({4} 3)">{one}</g><g transform="translate({at[0]} {at[1]})">{two}</g>')


# ---------- small cards and the footer ----------
def small(label):
    return svg(208, 248, label, IDLE, f'<g transform="translate(4 3)">{card(200, 236, label, product(label), 20, 42, 16, "rgba(110,118,129,.55)")}</g>')


def footer(theme, mobile):
    t = THEME[theme]
    if mobile:
        W, H, cw, ch, y, xs, tx, ty, ts, tb = 400, 300, 92, 118, 152, (24, 154, 284), 24, 62, 42, 18
    else:
        W, H, cw, ch, y, xs, tx, ty, ts, tb = 880, 210, 96, 122, 44, (464, 604, 744), 40, 98, 50, 20
    cta = "Say hi on LinkedIn"
    fill, on = (INK, WHITE) if theme == "light" else (YELLOW, INK)
    sign = lambda s, i: text(s, "body", 34, (xs[i] + cw + xs[i + 1]) / 2, y + ch / 2 + 12, t["name"], "middle")
    question = lambda w, h: f'<rect width="{w}" height="{h}" fill="{RED}"/><g class="qm">{text("?", "title", h * .86, w / 2, h * .8, WHITE, "middle")}</g>'
    put = lambda i, label, art, cls="": f'<g transform="translate({xs[i]} {y})"><g class="{cls}">{card(cw, ch, label, art, 15)}</g></g>'
    css = (".qm{animation:qm 2.8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 90%}@keyframes qm{0%,55%,100%{transform:none}62%{transform:rotate(-14deg) scale(1.08)}70%{transform:rotate(12deg) scale(1.08)}78%{transform:rotate(-7deg)}86%{transform:rotate(4deg)}}"
           ".wv{animation:wv 2.8s ease-in-out infinite;transform-box:fill-box;transform-origin:center}@keyframes wv{0%,50%,100%{transform:none}64%{transform:translateY(-7px) rotate(-2deg)}76%{transform:none}}")
    return svg(W, H, f"You + me = ? {cta}.", css, table(W, H, t) + text("You + me = ?", "title", ts, tx, ty, t["name"])
               + f'<rect x="{tx}" y="{ty + 26}" width="{width(cta, "body", tb) + 36:.1f}" height="40" rx="20" fill="{fill}"/>' + text(cta, "body", tb, tx + 18, ty + 53, on)
               + put(0, "you", you) + sign("+", 0) + put(1, "me", me) + sign("=", 1) + put(2, "next", question, "wv") + "</g>")
