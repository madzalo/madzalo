#!/usr/bin/env python3
"""Draw a contribution line chart card that matches the other profile cards.

Usage: activity_chart.py <calendar.json> <out.svg>

<calendar.json> is the response of:
  gh api graphql -f query='query { user(login: "madzalo") {
    contributionsCollection { contributionCalendar {
      totalContributions weeks { contributionDays { date contributionCount } } } } } }'
"""

import json
import sys
from datetime import date

W, H = 495, 165
LEFT, RIGHT, TOP, BOTTOM = 25, 470, 58, 132

INK, VIOLET, DEEP, NIGHT, LAVENDER, OFF_WHITE = (
    "#0D0A1A", "#7B5CFF", "#4A2BD6", "#1B0C5E", "#B7A8FF", "#F7F6FB")
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif"


def smooth_path(pts):
    """Catmull-Rom spline through pts, as cubic Bezier segments."""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        # keep the curve from dipping below the baseline
        c1 = (c1[0], min(c1[1], BOTTOM))
        c2 = (c2[0], min(c2[1], BOTTOM))
        d += (f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f}"
              f" {p2[0]:.1f},{p2[1]:.1f}")
    return d


def main(src, out):
    cal = json.load(open(src))["data"]["user"]["contributionsCollection"][
        "contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"] if w["contributionDays"]]
    totals = [sum(d["contributionCount"] for d in w) for w in weeks]
    starts = [date.fromisoformat(w[0]["date"]) for w in weeks]
    total = cal["totalContributions"]

    peak = max(max(totals), 1)
    step = (RIGHT - LEFT) / (len(totals) - 1)
    pts = [(LEFT + i * step, BOTTOM - (t / peak) * (BOTTOM - TOP))
           for i, t in enumerate(totals)]
    line = smooth_path(pts)
    area = f"{line} L{RIGHT},{BOTTOM} L{LEFT},{BOTTOM} Z"

    grid = "".join(
        f'<line x1="{LEFT}" x2="{RIGHT}" y1="{y:.1f}" y2="{y:.1f}" '
        f'stroke="{NIGHT}" stroke-width="1"/>'
        for y in (TOP, (TOP + BOTTOM) / 2, BOTTOM))

    # month labels at the first week of every other month
    labels, seen = [], set()
    for i, s in enumerate(starts):
        key = (s.year, s.month)
        if key in seen or s.day > 7:
            continue
        seen.add(key)
        if len(seen) % 2:
            labels.append(f'<text x="{LEFT + i * step:.1f}" y="151" '
                          f'class="axis">{s.strftime("%b")}</text>')

    lx, ly = pts[-1]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
  <title id="t">Contribution Activity</title>
  <desc id="d">{total:,} contributions in the last year, by week.</desc>
  <style>
    .header {{ font: 600 18px {FONT}; fill: {LAVENDER}; }}
    .sub {{ font: 400 12px {FONT}; fill: {OFF_WHITE}; opacity: .75; }}
    .sub b {{ font-weight: 700; fill: {LAVENDER}; }}
    .axis {{ font: 400 10px {FONT}; fill: {LAVENDER}; opacity: .7; text-anchor: middle; }}
    .line {{ stroke-dasharray: 1400; stroke-dashoffset: 1400; animation: draw 1.8s ease-out .2s forwards; }}
    .area {{ opacity: 0; animation: fade .9s ease-out 1.2s forwards; }}
    .dot {{ opacity: 0; animation: fade .4s ease-out 1.9s forwards; }}
    @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
    @keyframes fade {{ to {{ opacity: 1; }} }}
  </style>
  <defs>
    <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{VIOLET}" stop-opacity=".45"/>
      <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{DEEP}"/>
      <stop offset="1" stop-color="{VIOLET}"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" rx="4.5" width="{W - 1}" height="{H - 1}" fill="{INK}"/>
  <text x="25" y="35" class="header">Contribution Activity</text>
  <text x="{RIGHT}" y="35" class="sub" text-anchor="end"><tspan font-weight="700" fill="{LAVENDER}">{total:,}</tspan> in the last year</text>
  {grid}
  <path class="area" d="{area}" fill="url(#fill)"/>
  <path class="line" d="{line}" fill="none" stroke="url(#stroke)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
  <circle class="dot" cx="{lx:.1f}" cy="{ly:.1f}" r="3.5" fill="{OFF_WHITE}" stroke="{VIOLET}" stroke-width="2"/>
  {''.join(labels)}
</svg>
"""
    open(out, "w").write(svg)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
