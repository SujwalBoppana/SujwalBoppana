#!/usr/bin/env python3
"""Draw the live activity card for the profile README.

Runs in GitHub Actions once a day with the workflow's own GITHUB_TOKEN, reads
public data through the GraphQL API, and writes activity-dark.svg and
activity-light.svg. No third-party service, standard library only.

    GITHUB_TOKEN=... python3 scripts/stats.py --user SujwalBoppana --out dist
    python3 scripts/stats.py --fixture sample.json --out dist   # offline
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_assets import MONO, SANS, THEMES, frame, label, svg_open, x  # noqa: E402

# Markup and config are left out so the bar shows the languages you write.
SKIP_LANGS = {"HTML", "CSS", "SCSS", "Less", "Dockerfile", "Makefile", "Shell", "Batchfile",
              "PowerShell", "Procfile", "Jupyter Notebook"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    pullRequests(states: MERGED) { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch(login: str, token: str) -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


def public_calendar(login: str) -> dict | None:
    """The calendar exactly as the public profile page shows it.

    The workflow token only sees public repositories, so the GraphQL calendar
    misses private work that the profile itself counts. The public page
    includes those counts when "private contributions" is on in profile
    settings. Returns None if the page can't be read, and the GraphQL
    calendar is used instead.
    """
    try:
        req = urllib.request.Request(f"https://github.com/users/{login}/contributions",
                                     headers={"User-Agent": "profile-stats"})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = r.read().decode("utf-8", "replace")
    except OSError as e:
        print(f"public calendar unavailable: {e}", file=sys.stderr)
        return None
    dates = {}
    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", page):
        d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        i = re.search(r'\bid="([^"]+)"', tag)
        if d and i:
            dates[i.group(1)] = d.group(1)
    counts = {}
    for for_id, text in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        if for_id in dates:
            m = re.match(r"\s*([\d,]+)\s+contribution", text)
            counts[dates[for_id]] = int(m.group(1).replace(",", "")) if m else 0
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    if len(counts) < 300 or not total:
        print(f"public calendar not understood ({len(counts)} days)", file=sys.stderr)
        return None
    weeks, week = [], []
    for day in sorted(counts):
        if week and dt.date.fromisoformat(day).weekday() == 6:   # weeks start on Sunday
            weeks.append({"contributionDays": week})
            week = []
        week.append({"date": day, "contributionCount": counts[day]})
    if week:
        weeks.append({"contributionDays": week})
    return {"totalContributions": int(total.group(1).replace(",", "")), "weeks": weeks}


def summarise(u: dict) -> dict:
    repos = u["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    langs: dict[str, list] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            if n in SKIP_LANGS:
                continue
            langs.setdefault(n, [0, e["node"]["color"] or "#888888"])[0] += e["size"]
    total = sum(v[0] for v in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
    top = [(n, v[0] / total, v[1]) for n, v in top]

    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, run)
    current = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"] > 0:
            current += 1
        elif i == 0:
            continue          # today may simply not have activity yet
        else:
            break
    active = sum(1 for d in days if d["contributionCount"] > 0)
    return dict(
        total=cc["contributionCalendar"]["totalContributions"],
        current=current, longest=longest, active=active,
        stars=stars, repos=u["repositories"]["totalCount"], prs=u["pullRequests"]["totalCount"],
        reviews=cc["totalPullRequestReviewContributions"],
        weeks=[[d["contributionCount"] for d in w["contributionDays"]]
               for w in cc["contributionCalendar"]["weeks"]],
        langs=top,
        since=u["createdAt"][:4],
        updated=dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y"),
    )


def level(n: int, peak: int) -> int:
    if n <= 0:
        return 0
    if peak <= 4:
        return min(4, n)
    q = n / peak
    return 1 if q <= 0.25 else 2 if q <= 0.5 else 3 if q <= 0.75 else 4


def card(s: dict, t: dict, theme: str) -> str:
    W, H = 1280, 420
    out = [svg_open(W, H, f"GitHub activity: {s['total']} contributions in the last year"), frame(W, H, t)]
    out.append(label(40, 44, "§ ACTIVITY  ·  LAST 12 MONTHS", t))
    out.append(f'<text x="{W-40}" y="44" text-anchor="end" font-family="{MONO}" font-size="12" '
               f'fill="{t["ink3"]}">updated {x(s["updated"])} · refreshed daily</text>\n')

    stats = [(f"{s['total']:,}", "contributions"), (f"{s['current']}d", "current streak"),
             (f"{s['longest']}d", "longest streak"), (f"{s['active']}", "active days"),
             (f"{s['prs']:,}", "merged PRs, all time"), (f"{s['stars']:,}", "stars earned")]
    col = (W - 80) / len(stats)
    for i, (v, k) in enumerate(stats):
        cx = 40 + i * col
        out.append(f'<text x="{cx}" y="104" font-family="{SANS}" font-size="34" font-weight="700" '
                   f'letter-spacing="-0.8" fill="{t["accent"] if i == 0 else t["ink"]}">{x(v)}</text>\n')
        out.append(f'<text x="{cx+1}" y="128" font-family="{MONO}" font-size="12" letter-spacing="1" '
                   f'fill="{t["ink3"]}">{x(k.upper())}</text>\n')

    # heatmap
    weeks = s["weeks"][-53:]
    peak = max([max(w) for w in weeks if w] + [1])
    cell, gap = 15, 4
    hx = W - 40 - len(weeks) * (cell + gap) + gap
    hx = max(40, hx)
    hy = 160
    ramp = [(t["panel2"], 1), (t["accent"], 0.28), (t["accent"], 0.5), (t["accent"], 0.75), (t["accent"], 1)]
    for wi, w in enumerate(weeks):
        for di, n in enumerate(w):
            lv = level(n, peak)
            out.append(f'<rect x="{hx + wi*(cell+gap)}" y="{hy + di*(cell+gap)}" width="{cell}" height="{cell}" '
                       f'rx="3.5" fill="{ramp[lv][0]}" fill-opacity="{ramp[lv][1]}" stroke="{t["line2"] if lv == 0 else "none"}"/>\n')

    for di, name in ((1, "mon"), (3, "wed"), (5, "fri")):
        out.append(f'<text x="{hx-10}" y="{hy + di*(cell+gap) + 11.5}" text-anchor="end" font-family="{MONO}" '
                   f'font-size="11" fill="{t["ink3"]}">{name}</text>\n')
    ly0 = hy + 6 * (cell + gap) + 11.5
    out.append(f'<text x="40" y="{ly0}" font-family="{MONO}" font-size="11" fill="{t["ink3"]}">less</text>\n')
    for i, (c, op) in enumerate(ramp):
        out.append(f'<rect x="{76 + i*17}" y="{ly0-11}" width="13" height="13" rx="3" fill="{c}" '
                   f'fill-opacity="{op}" stroke="{t["line2"] if i == 0 else "none"}"/>')
    out.append(f'<text x="{76 + 5*17 + 2}" y="{ly0}" font-family="{MONO}" font-size="11" fill="{t["ink3"]}">more</text>\n')

    # languages
    ly = 318
    out.append(f'<line x1="40" y1="{ly-14}" x2="{W-40}" y2="{ly-14}" stroke="{t["line2"]}"/>\n')
    out.append(label(40, ly + 14, "LANGUAGES", t, 12))
    bx, bw = 200, W - 240
    cur = bx
    out.append(f'<clipPath id="bar-{theme}"><rect x="{bx}" y="{ly+3}" width="{bw}" height="12" rx="6"/></clipPath>\n')
    out.append(f'<g clip-path="url(#bar-{theme})">')
    for n, share, color in s["langs"]:
        w = bw * share / sum(v for _, v, _ in s["langs"])
        out.append(f'<rect x="{cur:.1f}" y="{ly+3}" width="{w+0.5:.1f}" height="12" fill="{color}"/>')
        cur += w
    out.append("</g>\n")
    lx = bx
    for n, share, color in s["langs"]:
        txt = f"{n} {share*100:.0f}%"
        out.append(f'<circle cx="{lx+5}" cy="{ly+44}" r="5" fill="{color}"/>'
                   f'<text x="{lx+16}" y="{ly+48.5}" font-family="{MONO}" font-size="13" fill="{t["ink2"]}">'
                   f'{x(txt)}</text>\n')
        lx += len(txt) * 7.8 + 44
    out.append(f'<text x="{W-40}" y="{H-20}" text-anchor="end" font-family="{MONO}" font-size="11" '
               f'fill="{t["ink4"]}">public repos, markup excluded · on GitHub since {x(s["since"])}</text>\n')
    out.append("</svg>\n")
    return "".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="SujwalBoppana")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--fixture", help="read a saved API response instead of calling GitHub")
    a = ap.parse_args()
    if a.fixture:
        u = json.loads(Path(a.fixture).read_text())
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set")
        u = fetch(a.user, token)
        cal = public_calendar(a.user)
        api_total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        if cal and cal["totalContributions"] >= api_total:
            u["contributionsCollection"]["contributionCalendar"] = cal
    s = summarise(u)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for theme, t in THEMES.items():
        (out / f"activity-{theme}.svg").write_text(card(s, t, theme), encoding="utf-8")
    print(f"{s['total']} contributions, {s['repos']} public repos, top: {[n for n, *_ in s['langs']]}")


if __name__ == "__main__":
    main()
