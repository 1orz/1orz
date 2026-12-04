#!/usr/bin/env python3
"""Refresh the dynamic parts of the profile README.

- img/overview-light.svg, img/overview-dark.svg: a transparent GitHub stats card
- README.md: the ASCII chart between the ascii_graph markers

Only the Python standard library is used. Needs GITHUB_TOKEN; GH_LOGIN defaults to 1orz.
With --commit (used in GitHub Actions) the changed files are committed through the
createCommitOnBranch API, so GitHub signs the commit and it shows as Verified.
Octicon paths come from primer/octicons (MIT).
"""
import datetime as dt
import html
import json
import os
import base64
import re
import subprocess
import sys
import urllib.request

LOGIN = os.environ.get("GH_LOGIN", "1orz")
TOKEN = os.environ.get("GITHUB_TOKEN")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = 28          # chart window
TICKS = 7          # x-axis ticks (every DAYS / TICKS days)
COLS_PER_TICK = 12
HEIGHT = 12

OCTICONS = {
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "repo-forked": "M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z",
    "git-pull-request": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
    "git-commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "calendar": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Zm10.75-4H2.75a.25.25 0 0 0-.25.25V6h11V3.75a.25.25 0 0 0-.25-.25Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"
}

THEMES = {
    "light": {"title": "#0969da", "text": "#1f2328", "muted": "#59636e", "icon": "#59636e"},
    "dark": {"title": "#4493f8", "text": "#f0f6fc", "muted": "#9198a1", "icon": "#9198a1"},
}


def graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-updater"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch_stats(now):
    profile = graphql(
        """query($login: String!) {
          user(login: $login) { login name createdAt followers { totalCount } pullRequests { totalCount } }
        }""",
        {"login": LOGIN},
    )["user"]

    stars = forks = repos = 0
    cursor = None
    while True:
        page = graphql(
            """query($login: String!, $cursor: String) {
              user(login: $login) {
                repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
                  pageInfo { hasNextPage endCursor }
                  nodes { stargazerCount forkCount }
                }
              }
            }""",
            {"login": LOGIN, "cursor": cursor},
        )["user"]["repositories"]
        for node in page["nodes"]:
            stars += node["stargazerCount"]
            forks += node["forkCount"]
            repos += 1
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    created = dt.datetime.fromisoformat(profile["createdAt"].replace("Z", "+00:00"))
    total = 0
    this_year = 0
    daily = {}
    for year in range(created.year, now.year + 1):
        start = max(created, dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc))
        end = min(now, dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        cal = graphql(
            """query($login: String!, $from: DateTime!, $to: DateTime!) {
              user(login: $login) {
                contributionsCollection(from: $from, to: $to) {
                  contributionCalendar {
                    totalContributions
                    weeks { contributionDays { date contributionCount } }
                  }
                }
              }
            }""",
            {"login": LOGIN, "from": start.isoformat(), "to": end.isoformat()},
        )["user"]["contributionsCollection"]["contributionCalendar"]
        total += cal["totalContributions"]
        if year == now.year:
            this_year = cal["totalContributions"]
        for week in cal["weeks"]:
            for day in week["contributionDays"]:
                daily[day["date"]] = day["contributionCount"]

    return {
        "login": profile["login"],
        "name": profile["name"] or profile["login"],
        "created": created.date().isoformat(),
        "followers": profile["followers"]["totalCount"],
        "prs": profile["pullRequests"]["totalCount"],
        "stars": stars,
        "forks": forks,
        "repos": repos,
        "total": total,
        "this_year": this_year,
        "daily": daily,
    }


def cumulative_series(stats, now):
    """Cumulative contributions sampled across the last DAYS days, one point per column."""
    points = TICKS * COLS_PER_TICK + 1
    today = now.date()
    start = dt.datetime.combine(today - dt.timedelta(days=DAYS), dt.time(), tzinfo=dt.timezone.utc)
    window = [today - dt.timedelta(days=i) for i in range(DAYS, -1, -1)]
    in_window = sum(stats["daily"].get(d.isoformat(), 0) for d in window)
    base = stats["total"] - in_window
    span = (now - start).total_seconds()
    series = []
    for i in range(points):
        t = start + dt.timedelta(seconds=span * i / (points - 1))
        value = base
        for d in window:
            count = stats["daily"].get(d.isoformat(), 0)
            day_start = dt.datetime.combine(d, dt.time(), tzinfo=dt.timezone.utc)
            day_end = min(day_start + dt.timedelta(days=1), now)
            if t >= day_end:
                value += count
            elif t > day_start:
                value += count * (t - day_start).total_seconds() / max((day_end - day_start).total_seconds(), 1)
        series.append(value)
    return series


def ascii_chart(series):
    """Line chart in the style of asciichart, followed by an x axis with day labels."""
    hi = max(series)
    lo = min(series)
    if hi == lo:
        hi = lo + 1
    rows = HEIGHT
    scale = rows / (hi - lo)

    def row_of(v):
        return int(round((v - lo) * scale))

    labels = [f"{hi - (hi - lo) * r / rows:,.1f}" for r in range(rows + 1)]
    width = max(len(x) for x in labels) + 2
    grid = [[" "] * len(series) for _ in range(rows + 1)]
    for x in range(len(series) - 1):
        y0, y1 = row_of(series[x]), row_of(series[x + 1])
        if y0 == y1:
            grid[rows - y0][x] = "─"
            continue
        grid[rows - y1][x] = "╭" if y1 > y0 else "╰"
        grid[rows - y0][x] = "╯" if y1 > y0 else "╮"
        for y in range(min(y0, y1) + 1, max(y0, y1)):
            grid[rows - y][x] = "│"
    first = row_of(series[0])
    lines = []
    for r in range(rows + 1):
        axis = "┼" if r == rows - first else "┤"
        lines.append(f"{labels[r]:>{width}} {axis}" + "".join(grid[r]).rstrip())

    tick = "─" * (COLS_PER_TICK - 1)
    lines.append(" " * width + " ┼" + "┬".join([tick] * TICKS) + "┤")
    step = DAYS // TICKS
    marks = [f"-{DAYS - i * step}d" for i in range(TICKS)] + ["now"]
    axis_line = [" "] * (width + 2 + TICKS * COLS_PER_TICK + 4)
    for i, mark in enumerate(marks):
        col = width + 1 + i * COLS_PER_TICK - len(mark) // 2
        axis_line[col:col + len(mark)] = list(mark)
    lines.append("".join(axis_line).rstrip())
    return "\n".join(lines)


def card(stats, theme, now):
    c = THEMES[theme]
    rows = [
        ("star", "星标 Stars", f"{stats['stars']:,}"),
        ("repo-forked", "派生 Forks", f"{stats['forks']:,}"),
        ("git-pull-request", "拉取请求 Pull requests", f"{stats['prs']:,}"),
        ("git-commit", "累计贡献 All-time contributions", f"{stats['total']:,}"),
        ("calendar", f"{now.year} 年贡献 Contributions in {now.year}", f"{stats['this_year']:,}"),
        ("repo", "公开仓库 Public repos (non-fork)", f"{stats['repos']:,}"),
    ]
    width, top, gap = 440, 64, 26
    height = top + gap * len(rows) + 14
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans CJK SC',Helvetica,Arial,sans-serif"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(stats["login"])} GitHub statistics">',
        f"<style>text{{font-family:{font}}}.t{{font-size:18px;font-weight:600;fill:{c['title']}}}.l{{font-size:14px;fill:{c['text']}}}.v{{font-size:14px;font-weight:600;fill:{c['text']}}}.u{{font-size:11px;fill:{c['muted']}}}</style>",
        f'<text class="t" x="20" y="34">{html.escape(stats["login"])} 的 GitHub 统计 · Stats</text>',
    ]
    for i, (icon, label, value) in enumerate(rows):
        y = top + gap * i
        out.append(f'<svg x="20" y="{y - 12}" width="16" height="16" viewBox="0 0 16 16"><path fill="{c["icon"]}" d="{OCTICONS[icon]}"/></svg>')
        out.append(f'<text class="l" x="46" y="{y + 1}">{html.escape(label)}</text>')
        out.append(f'<text class="v" x="{width - 20}" y="{y + 1}" text-anchor="end">{value}</text>')
    out.append(f'<text class="u" x="{width - 20}" y="{height - 6}" text-anchor="end">更新于 Updated {now.date().isoformat()}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def update_readme(chart):
    path = os.path.join(ROOT, "README.md")
    text = open(path, encoding="utf-8").read()
    start, end = "<!-- START_SECTION:ascii_graph -->", "<!-- END_SECTION:ascii_graph -->"
    block = f"{start}\n\n```\n{chart}\n```\n\n{end}"
    new, n = re.subn(re.escape(start) + r".*?" + re.escape(end), lambda _: block, text, flags=re.S)
    if n != 1:
        raise SystemExit("ascii_graph markers not found in README.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)


OUTPUTS = ["README.md", "img/overview-light.svg", "img/overview-dark.svg"]


def commit_via_api():
    """Commit changed outputs with createCommitOnBranch; GitHub signs commits made this way."""
    changed = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", *OUTPUTS],
                             capture_output=True, text=True, check=True).stdout.strip()
    if not changed:
        print("No changes")
        return
    head = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    additions = []
    for rel in OUTPUTS:
        with open(os.path.join(ROOT, rel), "rb") as f:
            additions.append({"path": rel, "contents": base64.b64encode(f.read()).decode()})
    result = graphql(
        """mutation($input: CreateCommitOnBranchInput!) {
          createCommitOnBranch(input: $input) { commit { oid url } }
        }""",
        {"input": {
            "branch": {"repositoryNameWithOwner": os.environ["GITHUB_REPOSITORY"], "branchName": os.environ["GITHUB_REF_NAME"]},
            "message": {"headline": "chore: update profile stats"},
            "expectedHeadOid": head,
            "fileChanges": {"additions": additions},
        }},
    )
    print("committed", result["createCommitOnBranch"]["commit"]["url"])


def main():
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is required")
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    stats = fetch_stats(now)
    update_readme(ascii_chart(cumulative_series(stats, now)))
    for theme in THEMES:
        with open(os.path.join(ROOT, "img", f"overview-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(card(stats, theme, now))
    print(f"stars={stats['stars']} forks={stats['forks']} followers={stats['followers']} prs={stats['prs']} "
          f"repos={stats['repos']} total={stats['total']} this_year={stats['this_year']}")
    if "--commit" in sys.argv:
        commit_via_api()


if __name__ == "__main__":
    main()
