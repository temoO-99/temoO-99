"""Draws assets/contributions.svg and assets/activity.svg from real GitHub data.

Uses only the standard library. glyphs.json holds outlines from Archivo (SIL Open Font License 1.1). Input: scripts/activity.json
  {"days": {"2026-07-07": 8, ...}, "until": "2026-12-23", "repos": [["name", "2026-12-23"], ...]}
"""
import json, pathlib
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
GLYPHS = json.loads((ROOT / "glyphs.json").read_text())
BG, INK, MUTED, RED, EDGE, DARK, CREAM = "#120d10", "#f6eeea", "#b9a8a6", "#ff4d43", "#7a4a4d", "#1a0608", "#f3e6e0"
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.mo{display:none}}"


def text(s, x, y, size, font, fill, anchor="start"):
    g = GLYPHS[font]
    s = "".join(c if c in g else "?" for c in s)
    k, width = size / 1000, sum(g[c][0] for c in s)
    x -= {"start": 0, "middle": width * k / 2, "end": width * k}[anchor]
    parts, pos = [], 0
    for c in s:
        if g[c][1]:
            parts.append(f'<path transform="translate({pos} 0)" d="{g[c][1]}"/>')
        pos += g[c][0]
    return f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.4f})">{"".join(parts)}</g>'


def save(name, w, h, title, css, body, bg):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t"><title id="t">{title}</title>'
        f'<style>{css}{STILL}</style><defs><clipPath id="k"><rect width="{w}" height="{h}" rx="20"/></clipPath></defs>'
        f'<g clip-path="url(#k)"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</g></svg>')


def contributions(days, until):
    """A year as a city: one tile per day, a tower for every active day."""
    loop, cw, rx, ry = 9, 14.4, -7, 11.5
    start = until - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)          # back to Sunday
    weeks = (until - start).days // 7 + 1
    ox, oy = 78, 222
    p = lambda c, r: (ox + c * cw + r * rx, oy + r * ry)
    quad = lambda *q: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "Z"
    peak = max(days.values(), default=1)
    css = (f".w{{opacity:0;animation:w {loop}s linear infinite}}@keyframes w{{0%{{opacity:0}}1.5%{{opacity:.95}}13%,100%{{opacity:0}}}}"
           f".b{{animation:b {loop}s cubic-bezier(.2,1.3,.4,1) infinite both}}"
           "@keyframes b{0%{transform:scaleY(0)}7%,88%{transform:scaleY(1)}93%,100%{transform:scaleY(0)}}"
           f".n{{animation:n {loop}s linear infinite both}}@keyframes n{{0%,5%{{opacity:0}}9%,86%{{opacity:1}}90%,100%{{opacity:0}}}}")
    tiles, waves, towers, months = [], [], [], []
    seen = None
    for c in range(weeks):
        col = []
        for r in range(7):
            d = start + timedelta(days=c * 7 + r)
            if d > until:
                continue
            x, y = p(c, r)
            g = 1.6
            col.append(quad((x + g, y + g), (x + cw - g, y + g), (x + cw + rx - g, y + ry - g + .6), (x + rx + g, y + ry - g + .6)))
        delay = c / weeks * loop * .62
        tiles.append("".join(col))
        waves.append(f'<path class="w mo" style="animation-delay:{delay:.2f}s" d="{"".join(col)}"/>')
        first = start + timedelta(days=c * 7)
        if first.month != seen and first.day <= 7 and c < weeks - 1:
            seen = first.month
            x, y = p(c, 7)
            months.append(text(first.strftime("%b"), x, y + 25, 20, "m", MUTED))
    active = sorted((r, c, n) for c in range(weeks) for r in range(7)
                    if (n := days.get(str(start + timedelta(days=c * 7 + r)), 0)) and start + timedelta(days=c * 7 + r) <= until)
    for r, c, n in active:
        x, y = p(c, r)
        h = 18 + 118 * n / max(peak, 6)
        a, b, e, f = (x, y), (x + cw, y), (x + cw + rx, y + ry), (x + rx, y + ry)
        up = lambda q: (q[0], q[1] - h)
        delay = c / weeks * loop * .62
        towers.append(
            f'<g class="b" style="animation-delay:{delay:.2f}s;transform-origin:{x:.1f}px {y + ry:.1f}px">'
            f'<path fill="{RED}" d="{quad(f, e, up(e), up(f))}"/><path fill="#a3231f" d="{quad(e, b, up(b), up(e))}"/>'
            f'<path fill="#ffd9d2" d="{quad(up(a), up(b), up(e), up(f))}"/></g>'
            + (f'<g class="n" style="animation-delay:{delay:.2f}s">{text(str(n), x + cw / 2, y - h - 10, 22, "x", INK, "middle")}</g>' if n > 1 else ""))
    body = (text("A year of contributions", 44, 68, 38, "x", INK)
            + text(f"Year to {until.day} {until:%b %Y}", 856, 66, 22, "m", MUTED, "end")
            + f'<path fill="#35232a" d="{"".join(tiles)}"/><g fill="{RED}">{"".join(waves)}</g>{"".join(months)}{"".join(towers)}')
    save("contributions.svg", 900, 350, f"Public GitHub contributions in the year to {until}", css, body, BG)


def activity(repos):
    """A commit line that runs through the most recently updated repositories."""
    loop, top, step = 8, 122, 46
    rows = repos[:6]
    h = top + step * len(rows) + 8
    end = top + step * (len(rows) - 1)
    css = (f".r{{animation:r {loop}s linear infinite}}@keyframes r{{0%{{transform:translateY(0);opacity:0}}3%{{opacity:1}}"
           f"70%{{transform:translateY({end - top + 8}px);opacity:1}}74%,100%{{transform:translateY({end - top + 8}px);opacity:0}}}}")
    body = [text("Latest activity", 44, 68, 38, "x", DARK),
            f'<path d="M58 {top - 8}V{end - 8}" stroke="{RED}" stroke-width="5"/>']
    for i, (name, day) in enumerate(rows):
        y, at = top + step * i, 3 + 67 * i / max(len(rows) - 1, 1)
        css += (f".g{i}{{animation:g{i} {loop}s ease-out infinite}}@keyframes g{i}{{0%,{at:.1f}%{{transform:none}}{at + 2:.1f}%{{transform:translateX(16px)}}{at + 13:.1f}%,100%{{transform:none}}}}"
                f".o{i}{{opacity:0;transform-origin:58px {y - 8}px;animation:o{i} {loop}s ease-out infinite}}@keyframes o{i}{{0%,{at:.1f}%{{transform:scale(1);opacity:0}}{at + .5:.1f}%{{opacity:.8}}{at + 12:.1f}%,100%{{transform:scale(3);opacity:0}}}}")
        d = date.fromisoformat(day)
        body.append(f'<circle class="o{i} mo" cx="58" cy="{y - 8}" r="9" fill="{RED}"/><circle cx="58" cy="{y - 8}" r="9" fill="{CREAM}" stroke="{RED}" stroke-width="5"/>'
                    f'<g class="g{i}">{text(name, 92, y, 27, "m", DARK)}</g>{text(f"{d.day} {d:%b %Y}", 856, y, 22, "m", "#5c4346", "end")}')
    body.append(f'<circle class="r mo" cx="58" cy="{top - 8}" r="6" fill="{DARK}"/>')
    save("activity.svg", 900, h, "Most recently updated public repositories: " + ", ".join(n for n, _ in rows), css, "".join(body), CREAM)


if __name__ == "__main__":
    data = json.loads((ROOT / "activity.json").read_text())
    contributions(data["days"], date.fromisoformat(data["until"]))
    activity(data["repos"])
