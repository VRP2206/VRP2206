"""Grow the README meadow from the public GitHub contribution calendar.

Each tuft of grass is one day: columns are weeks, rows are weekdays (Sunday at
the back). More contributions mean taller, greener grass, higher ground and flowers.
Standard library only. Usage: python scripts/landscape.py [saved_calendar.html]
"""
import datetime as dt
import json
import math
import random
import re
import sys
import urllib.request
from pathlib import Path

USER = "VRP2206"
ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / "scripts/glyphs.json").read_text(encoding="utf-8"))
W, H = 1200, 640
ROWS = 7

THEMES = {
    "light": dict(
        sky=["#5fb0c4", "#a9d3c6", "#fbe3b0", "#ffc98a"], orb="#fff3cf", glow="#ffe29a",
        far=["#a9c4b4", "#8db59a", "#6fa27c"], tree="#3f7350", cloud="#fff8ea",
        dry=("#dcc88c", "#c9ac62"), lush=("#8fbf5f", "#3f7d3a"), blade_dry=("#cdb571", "#a98a45"),
        blade=("#7db653", "#2c6a34"), tip="#cfe58a", soil="#4a3421", soil_text="#f5ead8",
        ink="#1f3a3a", sub="#28484a", flowers=["#e4572e", "#fff4dc", "#f2a541", "#d9486e"],
        wall="#f5ead8", roof="#b2622d", window="#6d8f94", mill="#fffaf0"),
    "dark": dict(
        sky=["#0b1230", "#16244a", "#27406a", "#43618a"], orb="#fdf3d3", glow="#a9c4ff",
        far=["#2c4668", "#223a57", "#1a2f45"], tree="#10232f", cloud="#5a759c",
        dry=("#3b5058", "#24353a"), lush=("#2f6650", "#143c2e"), blade_dry=("#557069", "#36504b"),
        blade=("#4a9468", "#1d5a40"), tip="#9fe0a0", soil="#0d1512", soil_text="#c9d6c4",
        ink="#fdf3d3", sub="#c8d6ee", flowers=["#ff9a62", "#fdf3d3", "#ffd166", "#f58fb0"],
        wall="#3a4560", roof="#1c2438", window="#ffd166", mill="#b9c8e0"),
}


def fetch(path=None):
    if path:
        page = Path(path).read_text(encoding="utf-8")
    else:
        req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                     headers={"User-Agent": "profile-meadow"})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = r.read().decode("utf-8")
    tips = dict(re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', page))
    days = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        date = re.search(r'data-date="([^"]+)"', tag)[1]
        tip = tips[re.search(r'\bid="([^"]+)"', tag)[1]]
        n = re.match(r"([\d,]+) contribution", tip)
        if not n and not tip.startswith("No contributions"):
            raise SystemExit(f"Unexpected calendar text: {tip!r}")
        days[dt.date.fromisoformat(date)] = int(n[1].replace(",", "")) if n else 0
    if len(days) < 360:
        raise SystemExit(f"Only {len(days)} days found; keeping the old picture.")
    return days


def mix(a, b, t):
    t = max(0, min(1, t))
    pa, pb = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def text(s, x, y, size, fill, font="text", anchor="start"):
    g, k = GLYPHS[font], size / 100
    if anchor != "start":
        x -= sum(g[c][0] for c in s) * k * (0.5 if anchor == "middle" else 1)
    out, pen = [], 0
    for c in s:
        if g[c][1]:
            out.append(f'<path transform="translate({pen:.1f})" d="{g[c][1]}"/>')
        pen += g[c][0]
    return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({k:.3f})">{"".join(out)}</g>'


def ridge(rng, base, amp, step=40):
    a, b, c = (rng.uniform(0, 6.28) for _ in range(3))
    return [(x, base - amp * (0.5 * math.sin(x / 210 + a) + 0.3 * math.sin(x / 97 + b) + 0.2 * math.sin(x / 47 + c)))
            for x in range(-20, W + 60, step)]


def curve(pts):
    d = f"M{pts[0][0]:.0f} {pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        m = (x0 + x1) / 2
        d += f"C{m:.0f} {y0:.1f} {m:.0f} {y1:.1f} {x1:.0f} {y1:.1f}"
    return d


def at(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * t * t * (3 - 2 * t)
    return pts[-1][1]


def pine(x, y, h, fill):
    w = h * 0.34
    return (f'<path fill="{fill}" d="M{x:.0f} {y - h:.0f}l{w * .6:.1f} {h * .42:.1f}h{-w * .25:.1f}l{w * .4:.1f} {h * .3:.1f}'
            f'h{-w * .25:.1f}l{w * .5:.1f} {h * .28:.1f}h{-2 * w:.1f}l{w * .5:.1f} {-h * .28:.1f}h{-w * .25:.1f}'
            f'l{w * .4:.1f} {-h * .3:.1f}h{-w * .25:.1f}z"/>')


def draw(days, name):
    t, night = THEMES[name], name == "dark"
    rng = random.Random(7)
    first = min(days)
    weeks = (max(days) - first).days // 7 + 1
    total, peak = sum(days.values()), max(max(days.values()), 1)
    col = W / weeks
    weekly = [sum(days.get(first + dt.timedelta(w * 7 + d), 0) for d in range(7)) for w in range(weeks)]
    level = [math.sqrt(v / max(max(weekly), 1)) for v in weekly]
    kernel = [(o, math.exp(-o * o / 5)) for o in range(-4, 5)]
    lush = []
    for w in range(weeks):
        near = [(level[w + o], k) for o, k in kernel if 0 <= w + o < weeks]
        lush.append(sum(v * k for v, k in near) / sum(k for _, k in near))
    top = max(max(lush), 0.01)
    lush = [v / top for v in lush]

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">'
         f'<title id="t">Rahul Vedant Pemsing. A meadow grown from {total:,} GitHub contributions in the last year.</title>'
         '<style>@media (prefers-reduced-motion:no-preference){'
         '.w{animation:w 5s ease-in-out infinite alternate}@keyframes w{from{transform:skewX(-2.5deg)}to{transform:skewX(3.5deg)}}'
         '.c{animation:c 90s linear infinite alternate}@keyframes c{to{transform:translateX(130px)}}'
         '.r{animation:r 9s linear infinite}@keyframes r{to{transform:rotate(360deg)}}'
         '.f{animation:f 5s ease-in-out infinite alternate}@keyframes f{from{opacity:.1;transform:translate(0,6px)}to{opacity:1;transform:translate(12px,-14px)}}'
         '.k{animation:k 4s ease-in-out infinite alternate}@keyframes k{from{opacity:.3}}}</style><defs>'
         '<linearGradient id="s" x2="0" y2="1">' + "".join(
             f'<stop offset="{p}" stop-color="{c}"/>' for p, c in zip((0, .3, .55, .75), t["sky"])) + '</linearGradient>'
         f'<radialGradient id="g"><stop stop-color="{t["glow"]}" stop-opacity=".85"/><stop offset=".35" stop-color="{t["glow"]}" stop-opacity=".3"/>'
         f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
         f'<radialGradient id="h"><stop stop-color="{t["window"]}" stop-opacity=".5"/><stop offset="1" stop-color="{t["window"]}" stop-opacity="0"/></radialGradient>'
         f'<clipPath id="v"><rect width="{W}" height="{H}" rx="24"/></clipPath>']
    for r in range(ROWS):
        z = r / (ROWS - 1)
        stops = "".join(f'<stop offset="{w / (weeks - 1):.3f}" stop-color="{mix(mix(*t["dry"], z), mix(*t["lush"], z), lush[w] * 1.25)}"/>'
                        for w in range(0, weeks, 3))
        o.append(f'<linearGradient id="r{r}">{stops}</linearGradient>')
    o.append(f'</defs><g clip-path="url(#v)"><rect width="{W}" height="{H}" fill="url(#s)"/>')

    if night:
        for i in range(110):
            x, y, r = rng.uniform(0, W), rng.uniform(0, 300) , rng.choice((.8, 1, 1.3, 1.9))
            tw = f' class="k" style="animation-delay:-{rng.uniform(0, 8):.1f}s"' if i % 6 == 0 else ""
            o.append(f'<circle{tw} cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" opacity="{rng.uniform(.35, .95):.2f}"/>')
    ox, oy, orad = (985, 120, 40) if night else (985, 215, 54)
    o.append(f'<circle cx="{ox}" cy="{oy}" r="{260 if night else 330}" fill="url(#g)"/><circle cx="{ox}" cy="{oy}" r="{orad}" fill="{t["orb"]}"/>')
    if night:
        o.append(f'<g fill="#d9cfae" opacity=".55"><circle cx="{ox - 12}" cy="{oy - 8}" r="8"/><circle cx="{ox + 13}" cy="{oy + 10}" r="5.5"/><circle cx="{ox + 8}" cy="{oy - 18}" r="4"/></g>')
    for i, (x, y, s) in enumerate(((745, 84, .9), (1075, 70, .7), (850, 180, .55), (590, 262, .5))):
        o.append(f'<g class="c" style="animation-delay:-{i * 31}s"><path transform="translate({x} {y}) scale({s})" fill="{t["cloud"]}" opacity="{.28 if night else .8}" '
                 'd="M0 30h150a20 20 0 0 0 2-40a30 30 0 0 0-46-22a42 42 0 0 0-76 12a26 26 0 0 0-30 50z"/></g>')

    # Hills fade into the sky with distance.
    hills = [ridge(rng, 318, 58), ridge(rng, 352, 40), ridge(rng, 384, 26)]
    for i, pts in enumerate(hills):
        if i == 2:
            for _ in range(46):
                x = rng.choice((rng.uniform(0, 420), rng.uniform(850, W)))
                o.append(pine(x, at(pts, x) + 5, rng.uniform(20, 42), mix(t["far"][2], t["tree"], rng.uniform(.4, .9))))
        o.append(f'<path fill="{t["far"][i]}" d="{curve(pts)}V{H}H-20z"/>')

    # The homelab: a cabin that never turns its lights off, with its own turbine.
    cx, cy = 640, at(hills[2], 640) + 6
    if night:
        o.append(f'<circle cx="{cx}" cy="{cy - 18:.0f}" r="110" fill="url(#h)"/>')
    o.append(f'<g transform="translate({cx} {cy:.0f})"><path fill="{t["roof"]}" d="M14-62h9v22h-9z"/><path fill="{t["wall"]}" d="M-30-32h60V6h-60z"/>'
             f'<path fill="{t["roof"]}" d="M-39-30L0-60 39-30z"/><path fill="{t["window"]}" d="M-20-22h15v14h-15zM8-22h14V6H8z"/></g>')
    mx, my = 745, at(hills[2], 745) + 6
    blade = f'<path d="M-3 0Q-6-26 0-54Q5-26 3 0z"/>'
    o.append(f'<g transform="translate({mx} {my:.0f})" fill="{t["mill"]}"><path d="M-3.5 0L-1.6-104h3.2L3.5 0z"/><g transform="translate(0 -104)"><g class="r">'
             f'{blade}<g transform="rotate(120)">{blade}</g><g transform="rotate(240)">{blade}</g></g><circle r="4.5"/></g></g>')

    # The meadow, back row (Sunday) to front row (Saturday).
    flies = []
    for r in range(ROWS):
        z = r / (ROWS - 1)
        base, size = 420 + 172 * z ** 1.15, .62 + .55 * z
        lift = 78 * (1 - z) ** .8 + 6
        ground = [((w + .5) * col, base - lift * lush[w] + 3 * math.sin(w * .7 + r * 2)) for w in range(weeks)]
        ground = [(-20, ground[0][1])] + ground + [(W + 20, ground[-1][1])]
        o.append(f'<path fill="url(#r{r})" d="{curve(ground)}V{H}H-20z"/>')
        # Short turf scattered over the whole band, so rows melt into each other.
        turf = {}
        for w in range(weeks):
            for _ in range(9 + round(9 * lush[w])):
                x, deep = (w + rng.random()) * col, rng.random()
                y, h = at(ground, x) + 4 + deep * 30 * size, size * rng.uniform(5, 9 + 9 * lush[w])
                tone = (round(lush[w] * 4), rng.random() < .5)
                lean = rng.uniform(-.4, .4) * h
                turf[tone] = turf.get(tone, "") + f"M{x - 1.3:.0f} {y:.0f}l{lean + 1.3:.1f} {-h:.1f} {1.3 - lean:.1f} {h:.1f}z"
        for (step, pale), d in sorted(turf.items()):
            a = mix(mix(*t["blade_dry"], z), mix(*t["blade"], z), step / 4)
            o.append(f'<path fill="{mix(a, t["tip"], .3) if pale else a}" opacity=".6" d="{d}"/>')
        for start in range(0, weeks, 9):
            body, blooms = [], []
            for w in range(start, min(start + 9, weeks)):
                day = first + dt.timedelta(w * 7 + r)
                if day not in days:
                    continue
                n, d = days[day], random.Random(day.toordinal())
                v = (math.log1p(n) / math.log1p(peak)) ** 1.25
                x0 = (w + .5) * col
                paths = {0: "", 1: "", 2: ""}
                for _ in range(8 + round(13 * v) if n else 2):
                    x = x0 + d.uniform(-.8, .8) * col
                    y = at(ground, x) + 3 + d.random() * 10 * size
                    h = size * (9 + 84 * v) * d.uniform(.55, 1)
                    lean, bw = d.uniform(-.3, .36) * h, size * (1.3 + 1.5 * v)
                    paths[d.choice((0, 0, 1, 1, 2))] += (f"M{x - bw:.1f} {y:.1f}q{lean * .15:.1f} {-h * .6:.1f} {lean + bw:.1f} {-h:.1f}"
                                                        f"q{bw - lean * .5:.1f} {h * .5:.1f} {bw - lean:.1f} {h:.1f}z")
                    if n and v > .5 and d.random() < .3 * v:
                        blooms.append((x + lean, y - h, size * d.uniform(3.2, 5), d.choice(t["flowers"])))
                g = lush[w] * .45 + (.55 if n else 0)
                a = mix(mix(*t["blade_dry"], z), mix(*t["blade"], z), g)
                for i, c in enumerate((a, mix(a, t["soil"], .22), mix(a, t["tip"], .15 + .4 * v))):
                    if paths[i]:
                        body.append(f'<path fill="{c}" d="{paths[i]}"/>')
                if night and v > .45 and d.random() < .55:
                    flies.append((x0 + d.uniform(-20, 20), base - lift * lush[w] - size * 90 * v - d.uniform(-20, 30)))
            for x, y, s, c in blooms:
                petals = "".join(f'<circle cx="{x + s * .75 * math.cos(q):.1f}" cy="{y + s * .75 * math.sin(q):.1f}" r="{s * .62:.1f}"/>'
                                 for q in (.3, 1.56, 2.81, 4.07, 5.33))
                body.append(f'<g fill="{c}">{petals}</g><circle cx="{x:.1f}" cy="{y:.1f}" r="{s * .42:.1f}" fill="{"#7a4a12" if c != t["flowers"][0] else "#3a1d10"}"/>')
            o.append(f'<g class="w" style="transform-origin:0 {base - lift * .4:.0f}px;animation-delay:-{(start * .22 + r * .7) % 10:.1f}s">{"".join(body)}</g>')
    for i, (x, y) in enumerate(flies):
        o.append(f'<g class="f" style="animation-delay:-{i * 1.7 % 10:.1f}s"><circle cx="{x:.0f}" cy="{y:.0f}" r="9" fill="#ffe27a" opacity=".22"/><circle cx="{x:.0f}" cy="{y:.0f}" r="2.6" fill="#fff0a8"/></g>')

    # Soil with the months, so the meadow still reads as a calendar.
    o.append(f'<path fill="{t["soil"]}" d="{curve([(x, 609 + 2.5 * math.sin(x / 60)) for x in range(-20, W + 60, 40)])}V{H}H-20z"/>')
    seen = None
    for w in range(weeks):
        day = first + dt.timedelta(w * 7)
        if day.month != seen and day.day <= 7 and w < weeks - 1:
            o.append(text(day.strftime("%b"), (w + .5) * col, 632, 18, t["soil_text"], anchor="middle"))
        seen = day.month
    o.append(text("Rahul Vedant", 48, 112, 88, t["ink"], "display") + text("Pemsing", 48, 200, 88, t["ink"], "display"))
    o.append(text(f"{total:,} contributions grew this meadow", 52, 250, 28, t["sub"]))
    o.append("</g></svg>\n")
    return "\n".join(o)


if __name__ == "__main__":
    calendar = fetch(*sys.argv[1:2])
    for theme in THEMES:
        (ROOT / f"assets/meadow-{theme}.svg").write_text(draw(calendar, theme), encoding="utf-8", newline="\n")
    print(f"{sum(calendar.values()):,} contributions over {len(calendar)} days")
