"""Draws the last year of GitHub contributions as a rose garden (dark and light SVG).

Standard library only. Needs GITHUB_TOKEN and GITHUB_USER, or a saved
calendar passed as the first argument: [["2026-12-22", level, count], ...]
"""
import datetime as dt
import json
import math
import os
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = json.loads((ROOT / "scripts" / "parts.json").read_text())
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""

THEMES = {
    "dark": dict(bg0="#33171a", bg1="#160d0f", ink="#e9e4e1", sub="#b59c97", thorn="#6b3f3e", dot="#5b3c3c",
                 rose=[("#6b1c21", "#a5343a"), ("#8c1d22", "#cb4145"), ("#ab2127", "#e85a58"), ("#d02a2f", "#ff7c6b")], line="#24060a"),
    "light": dict(bg0="#f6efe9", bg1="#ddd3ce", ink="#322123", sub="#614946", thorn="#a5807a", dot="#b9a39d",
                  rose=[("#c9807c", "#e3aaa3"), ("#b74a4b", "#d98280"), ("#9c1f25", "#cf4a4d"), ("#7a0a10", "#c4262b")], line="#4a0507"),
}
RADIUS = [5.4, 6.6, 7.8, 9.2]
LOOP, SHOT, LEFT, TOP, PITCH = 16, 1.5, 32, 86, 16


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": f"Bearer {token}", "User-Agent": login})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[d["date"], LEVELS.index(d["contributionLevel"]), d["contributionCount"]]
            for w in weeks for d in w["contributionDays"]]


def text(group, items, x, y, fill, gap=5):
    """Set pre-outlined words. An item missing from the parts is spelled glyph by glyph."""
    out = ""
    for item in items:
        for part in [item] if item in PARTS[group] else list(item):
            d, w = PARTS[group][part]
            out += f'<path transform="translate({x:.1f} {y})" d="{d}"/>'
            x += w
        x += gap
    return f'<g fill="{fill}">{out}</g>', x - gap


def flower(level, theme):
    r, (dark, bright) = RADIUS[level - 1], theme["rose"][level - 1]
    petals = "".join(f'<circle cx="{math.sin(k * 1.2566) * r * .46:.2f}" cy="{-math.cos(k * 1.2566) * r * .46:.2f}" r="{r * .54:.2f}"/>'
                     for k in range(5))
    curl = "M" + "L".join(f"{math.cos(a * .5) * r * .043 * a:.2f} {math.sin(a * .5) * r * .043 * a:.2f}" for a in range(17))
    return (f'<g id="f{level}"><g fill="{dark}" stroke="{theme["line"]}" stroke-width="1">{petals}</g><g fill="{dark}">{petals}</g>'
            f'<circle r="{r * .64:.2f}" fill="{bright}"/>'
            f'<path d="{curl}" fill="none" stroke="{theme["line"]}" stroke-width="{r * .13:.2f}" stroke-linecap="round"/></g>')


def render(days, name):
    t = THEMES[name]
    first = dt.date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # columns start on Sunday
    total = sum(d[2] for d in days)
    pct = SHOT / LOOP * 100
    css = f"""
.b{{animation:b .9s cubic-bezier(.2,1.5,.4,1) both}}@keyframes b{{from{{transform:scale(0) rotate(-90deg)}}}}
.n{{animation:n {LOOP}s infinite}}@keyframes n{{0%,.6%{{transform:none}}1.8%{{transform:rotate(22deg) scale(1.18)}}3.6%{{transform:rotate(-10deg)}}5.4%,100%{{transform:none}}}}
.s{{opacity:0;animation:s {LOOP}s infinite}}@keyframes s{{0%{{opacity:1;transform:translateX(-60px);animation-timing-function:linear}}{pct:.2f}%{{opacity:1;transform:translateX(960px)}}{pct + .1:.2f}%,100%{{opacity:0;transform:translateX(960px)}}}}
.p{{opacity:0;animation:p 6s ease-in infinite}}@keyframes p{{0%{{opacity:0;transform:none}}12%{{opacity:1}}55%{{transform:translate(-20px,46px) rotate(150deg)}}100%{{opacity:0;transform:translate(-6px,104px) rotate(320deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 258" role="img" '
           f'aria-label="{total:,} contributions in the last year, drawn as a rose garden"><style>{css}</style>'
           f'<defs><radialGradient id="g" cx=".78" cy=".5" r=".85"><stop offset="0" stop-color="{t["bg0"]}"/>'
           f'<stop offset="1" stop-color="{t["bg1"]}"/></radialGradient>'
           f'{"".join(flower(i, t) for i in (1, 2, 3, 4))}</defs>'
           f'<clipPath id="c"><rect width="900" height="258" rx="12"/></clipPath>'
           f'<g clip-path="url(#c)"><rect width="900" height="258" fill="url(#g)"/>']
    head, x = text("big", [f"{total:,}"], 26, 46, t["ink"])
    out.append(head + text("mid", ["contributions in the last year"], x + 10, 46, t["sub"])[0])

    dots, roses, seen, last_label = "", "", None, -9
    peak = max(days, key=lambda d: d[2])
    for i, (date, level, _) in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = LEFT + col * PITCH, TOP + row * PITCH + 8
        d = dt.date.fromisoformat(date)
        if row == 0 or i == 0:
            if d.month != seen and col - last_label >= 3 and col < 52:
                if seen is not None or d.day <= 14:
                    out.append(text("month", [d.strftime("%b")], x - 6, 76, t["sub"])[0])
                    last_label = col
                seen = d.month
        if not level:
            dots += f"M{x} {y}h0"
            continue
        wait = x / 1020 * SHOT + .06
        if date == peak[0]:
            for k in range(3):
                roses += (f'<g transform="translate({x} {y})"><path class="p" style="animation-delay:{3 + k * 2}s" '
                          f'fill="{t["rose"][3][k % 2]}" d="{PARTS["petal"]}"/></g>')
        roses += (f'<g transform="translate({x} {y})"><g class="b" style="animation-delay:{wait:.2f}s">'
                  f'<use class="n" style="animation-delay:{LOOP + wait:.2f}s" href="#f{level}"/></g></g>')
    out.append(f'<path d="{dots}" stroke="{t["dot"]}" stroke-width="3.2" stroke-linecap="round"/>')
    mid = TOP + 3 * PITCH + 8
    out.append(f'<g class="s"><path d="M-150 {mid}L0 {mid - 2.5}V{mid + 2.5}Z" fill="#f6462d" opacity=".8"/>'
               f'<path d="M-4 {mid - 4}H10Q20 {mid - 3} 23 {mid}Q20 {mid + 3} 10 {mid + 4}H-4Z" fill="#d9a184" stroke="#24060a" stroke-width=".7"/></g>')
    out.append(roses + f'<path d="{PARTS["vine"]}" fill="{t["thorn"]}"/>')

    legend, x = text("small", ["Less"], 26, 245, t["sub"])
    x += 14
    legend += f'<path d="M{x:.1f} 239h0" stroke="{t["dot"]}" stroke-width="3.2" stroke-linecap="round"/>'
    for i in (1, 2, 3, 4):
        x += 20
        legend += f'<use href="#f{i}" x="{x:.1f}" y="239"/>'
    out.append(legend + text("small", ["More"], x + 15, 245, t["sub"])[0])
    if peak[2]:
        d = dt.date.fromisoformat(peak[0])
        words = ["Busiest day:", d.strftime("%b"), str(d.day), "with", f"{peak[2]:,}"]
        width = text("small", words, 0, 0, "")[1]
        out.append(text("small", words, 874 - width, 245, t["sub"])[0])
    out.append("</g></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        calendar = json.loads(pathlib.Path(sys.argv[1]).read_text())
    else:
        calendar = fetch(os.environ["GITHUB_USER"], os.environ["GITHUB_TOKEN"])
    for theme in THEMES:
        (ROOT / "assets" / f"garden-{theme}.svg").write_text(render(calendar, theme))
    print(f"{sum(d[2] for d in calendar):,} contributions over {len(calendar)} days")
