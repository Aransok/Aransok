"""Draws the profile header: the Mozuk brain, and a river with one diamond per day of code.
Also refreshes the "last worked" and "last task" lines of the handoff in README.md.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. For a local preview:
  python3 .github/scripts/memory_river.py counts.txt   (daily counts, oldest first, ending today)
"""
import json
import math
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

USER = os.environ.get("USERNAME", "Aransok")
HERE = "mozuk"
WEEKS = 20
W, H = 1280, 572
THEMES = {
    "dark": {"text": "#E9EEF3", "muted": "#9AA7B4", "line": "#3DD6A3", "today": "#FFFFFF",
             "levels": ["#24303C", "#1C6B54", "#2A9E7B", "#3DD6A3", "#8FF5D2"], "line_o": .38},
    "light": {"text": "#0B0F14", "muted": "#4A5663", "line": "#0A6B4D", "today": "#0B0F14",
              "levels": ["#D3DAE1", "#A5E3CD", "#3DD6A3", "#14966D", "#0A6B4D"], "line_o": .30},
}


def releases():
    req = urllib.request.Request(f"https://api.github.com/repos/{USER}/mozuk/releases",
                                 headers={"User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=WEEKS * 7 + 7)
    query = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t)
      {contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {
            "u": USER, "f": start.isoformat(), "t": end.isoformat()}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    weeks = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [d["contributionCount"] for w in weeks for d in w["contributionDays"]]


def level(n, ranked):
    if not n:
        return 0
    return 1 + min(3, int(4 * ranked.index(n) / len(ranked)))


def place(i, total):
    """Seven lanes that leave the brain as one strand, spread out and drift to the right edge."""
    week, day = i // 7, i % 7
    t = (week + day / 7) / (total / 7 - 1 + 6 / 7)
    x = 462 + t * 770
    mid = 212 + 66 * math.sin(t * math.pi * 1.5) - 26 * t
    spread = 7 + 17 * min(1, t * 2.4)
    wobble = 5 * math.sin(i * 2.4) * min(1, t * 4)
    return x, mid + (day - 3) * spread + wobble


def diamond(x, y, r):
    return f"M{x:.1f} {y - r:.1f}L{x + r:.1f} {y:.1f}L{x:.1f} {y + r:.1f}L{x - r:.1f} {y:.1f}Z"


def draw(theme, counts, text):
    c = THEMES[theme]
    logo = open(f"{HERE}/brand/mozuk-logo-on-{theme}.svg", encoding="utf-8").read()
    logo = re.sub(r"^.*?<svg[^>]*>", "", logo, flags=re.S).rsplit("</svg>", 1)[0]
    counts = counts[-WEEKS * 7:]
    total = len(counts)
    ranked = sorted(set(n for n in counts if n))
    pts = [place(i, total) for i in range(total)]
    tip = (22 + (131.4 + 6) * 3.08, 96 + (12.9 + 21.8) * 3.08)

    lines = [f"M{tip[0]:.1f} {tip[1]:.1f}L{pts[d][0]:.1f} {pts[d][1]:.1f}" for d in (1, 3, 5)]
    for i in range(total):
        for j in (i + 7, i + 8 if i % 7 < 6 and i % 3 == 0 else None, i + 1 if i % 7 < 6 and i % 4 == 1 else None):
            if j and j < total and counts[i] and counts[j]:
                lines.append(f"M{pts[i][0]:.1f} {pts[i][1]:.1f}L{pts[j][0]:.1f} {pts[j][1]:.1f}")

    nodes = []
    for i, (x, y) in enumerate(pts):
        lv = level(counts[i], ranked)
        grow = 0.72 + 0.28 * min(1, i / total * 3)
        r = [2.2, 4.6, 6.2, 8.0, 10.4][lv] * grow
        last = i == total - 1
        cls = "d t" if last else "d"
        fill = c["today"] if last else c["levels"][lv]
        nodes.append(f'<path class="{cls}" style="--i:{i}" fill="{fill}" d="{diamond(x, y, max(r, 7) if last else r)}"/>')

    name, line = text["name"][0], text["line"][0]
    label = (f"Doan Idriz. I build AI agents and the memory they need. The Mozuk brain logo, with a river of "
             f"{total} diamonds flowing out of it, one for each day of the last {WEEKS} weeks. Bigger means more code.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">
<style>
.d{{animation:wake .7s ease-out both,pulse 9s ease-in-out infinite;animation-delay:calc(var(--i)*16ms),calc(3s + var(--i)*38ms)}}
.r{{animation:draw 2.2s ease-out both}}
.t{{animation:wake .7s ease-out both,now 2.4s ease-in-out infinite;animation-delay:calc(var(--i)*16ms),3s}}
@keyframes wake{{from{{opacity:0}}}}
@keyframes draw{{from{{opacity:0}}}}
@keyframes pulse{{0%,12%,100%{{opacity:1}}6%{{opacity:.35}}}}
@keyframes now{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<path class="r" d="{''.join(lines)}" fill="none" stroke="{c['line']}" stroke-width="1.5" stroke-opacity="{c['line_o']}"/>
<g>{''.join(nodes)}</g>
<g transform="translate(22 96) scale(3.08) translate(6 21.8)">{logo}</g>
<path transform="translate(530 470)" fill="{c['text']}" d="{name}"/>
<path transform="translate(535 534)" fill="{c['muted']}" d="{line}"/>
</svg>
"""


def refresh_handoff(counts, found, today):
    """Only two lines are live. Everything else in the README is written by hand."""
    back = next((i for i, n in enumerate(reversed(counts)) if n), None)
    newest = max((r for r in found if not r["draft"]), key=lambda r: r["published_at"], default=None)
    md = open("README.md", encoding="utf-8").read()
    if back is not None:
        md = re.sub(r"(?m)^mozuk handoff: last worked .*$",
                    f"mozuk handoff: last worked {today - timedelta(days=back):%Y-%m-%d}", md, count=1)
    if newest:
        md = re.sub(r"(?m)^last task: .*$", f"last task: released Mozuk {newest['tag_name'].lstrip('v')}", md, count=1)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(md)


def main():
    counts = [int(x) for x in open(sys.argv[1]).read().split()] if len(sys.argv) > 1 else fetch()
    text = json.load(open(f"{HERE}/brand/text.json"))
    for theme in THEMES:
        with open(f"{HERE}/header-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(draw(theme, counts, text))
    refresh_handoff(counts, releases(), datetime.now(timezone.utc).date())


if __name__ == "__main__":
    main()
