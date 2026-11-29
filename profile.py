"""Build the profile card SVGs (dark_mode.svg, light_mode.svg).

Run by .github/workflows/update-card.yml once a day. With GITHUB_TOKEN set it
fetches fresh public stats from the GitHub GraphQL API and saves them to
stats.json; without it, it reuses the last saved stats. Standard library only.
"""
import datetime as dt
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = "rchalasani93"
CAREER_START = dt.date(2018, 6, 1)  # first developer role (OUBT, Jun 2018)
WIDTH, HEIGHT = 985, 530
LINE = 20
ART_FONT, ART_LINE = 9.6, 11  # small type so the portrait has more detail
INFO_X = 412
INFO_CHARS = 56  # characters per info line, dots fill the gap

THEMES = {
    "dark": {"bg": "#121416", "border": "#2b2f33", "text": "#ebe6dc",
             "key": "#e0a73f", "value": "#d8d2c4", "dots": "#5b5f63", "art": "#a29d92"},
    "light": {"bg": "#f6f3ec", "border": "#ddd6c8", "text": "#1d1d1b",
              "key": "#9a6a12", "value": "#2b2b28", "dots": "#b3ad9f", "art": "#6d685e"},
}

# (key, value) rows; None is a blank line; a str is a section header.
def info_rows(stats, today):
    return [
        "rajesh@chalasani",
        ("OS", "Windows, Linux (WSL)"),
        ("Uptime", uptime(today)),
        ("Host", "CGI"),
        ("Kernel", "Java Full Stack Developer"),
        ("IDE", "Eclipse"),
        None,
        ("Languages.Programming", "Java, TypeScript, Python, SQL"),
        ("Languages.Frameworks", "Spring Boot, Angular, React"),
        ("Languages.Cloud", "AWS, Terraform, Docker, Kubernetes"),
        None,
        ("Hobbies.Software", "ROM hacks, Chrome extensions"),
        ("Hobbies.Writing", "Fantasy fiction, game design"),
        None,
        "Contact",
        ("Portfolio", "rchalasani93.github.io/portfolio"),
        ("LinkedIn", "in/rajesh-chalasani-26a86a252"),
        ("GitHub", "github.com/" + USER),
        None,
        "GitHub Stats",
        ("Repos", "{repos}  {{Contributed: {contributed}}}".format(**stats)),
        ("Stars", str(stats["stars"])),
        ("Commits", "{:,}".format(stats["commits"])),
        ("Followers", str(stats["followers"])),
    ]


def uptime(today):
    years = today.year - CAREER_START.year
    months = today.month - CAREER_START.month
    days = today.day - CAREER_START.day
    if days < 0:
        months -= 1
        prev_month_end = today.replace(day=1) - dt.timedelta(days=1)
        days += prev_month_end.day
    if months < 0:
        years -= 1
        months += 12

    def plural(n, word):
        return "{} {}{}".format(n, word, "" if n == 1 else "s")

    return ", ".join([plural(years, "year"), plural(months, "month"), plural(days, "day")])


# ---------- GitHub stats ----------

def graphql(token, query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + token, "User-Agent": USER + "-profile-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise RuntimeError(body["errors"][0].get("message", "GraphQL error"))
    return body["data"]


def fetch_stats(token):
    base = graphql(token, """
      query($login: String!) {
        user(login: $login) {
          createdAt
          followers { totalCount }
          repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, REPOSITORY]) { totalCount }
        }
      }""", {"login": USER})["user"]

    repos, stars, cursor = 0, 0, None
    while True:
        page = graphql(token, """
          query($login: String!, $cursor: String) {
            user(login: $login) {
              repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC) {
                totalCount
                nodes { stargazerCount }
                pageInfo { hasNextPage endCursor }
              }
            }
          }""", {"login": USER, "cursor": cursor})["user"]["repositories"]
        repos = page["totalCount"]
        stars += sum(n["stargazerCount"] for n in page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    # contributionsCollection covers at most one year, so walk year by year.
    commits = 0
    start = dt.datetime.fromisoformat(base["createdAt"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    while start < now:
        end = min(start + dt.timedelta(days=365), now)
        cc = graphql(token, """
          query($login: String!, $from: DateTime!, $to: DateTime!) {
            user(login: $login) {
              contributionsCollection(from: $from, to: $to) {
                totalCommitContributions
                restrictedContributionsCount
              }
            }
          }""", {"login": USER, "from": start.isoformat(), "to": end.isoformat()})
        c = cc["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]
        start = end

    return {
        "repos": repos,
        "contributed": base["repositoriesContributedTo"]["totalCount"],
        "stars": stars,
        "commits": commits,
        "followers": base["followers"]["totalCount"],
    }


# ---------- SVG ----------

def dots(key, value):
    n = INFO_CHARS - len(key) - len(value) - 4
    return " " + "." * max(n, 2) + " "


def render(theme, art_lines, rows):
    t = THEMES[theme]
    out = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        '<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'font-family="Consolas, Menlo, \'DejaVu Sans Mono\', monospace" font-size="16" '
        'role="img" aria-label="Rajesh Chalasani, Java Full Stack Developer">'.format(w=WIDTH, h=HEIGHT),
        "<style>",
        "text, tspan {{ white-space: pre; }} .k {{ fill: {key}; }} .v {{ fill: {value}; }} "
        ".d {{ fill: {dots}; }} .h {{ fill: {key}; font-weight: bold; }}".format(**t),
        "</style>",
        '<rect x="0.5" y="0.5" width="{}" height="{}" rx="6" fill="{}" stroke="{}"/>'.format(
            WIDTH - 1, HEIGHT - 1, t["bg"], t["border"]),
        '<text fill="{}" font-size="{}">'.format(t["art"], ART_FONT),
    ]
    top = (HEIGHT - len(art_lines) * ART_LINE) // 2 + ART_LINE - 2
    for i, line in enumerate(art_lines):
        out.append('<tspan x="20" y="{}">{}</tspan>'.format(top + i * ART_LINE, escape(line)))
    out.append("</text>")

    out.append('<text fill="{}">'.format(t["text"]))
    rule_len = INFO_CHARS
    for i, row in enumerate(rows):
        y = 30 + i * LINE
        if row is None:
            continue
        if isinstance(row, str):
            if i == 0:
                out.append('<tspan x="{x}" y="{y}" class="h">{t}</tspan><tspan class="d"> {r}</tspan>'.format(
                    x=INFO_X, y=y, t=escape(row), r="-" * (rule_len - len(row) - 1)))
            else:
                out.append('<tspan x="{x}" y="{y}" class="d">- </tspan><tspan class="h">{t}</tspan>'
                           '<tspan class="d"> {r}</tspan>'.format(
                               x=INFO_X, y=y, t=escape(row), r="-" * (rule_len - len(row) - 3)))
            continue
        key, value = row
        out.append('<tspan x="{x}" y="{y}" class="d">. </tspan><tspan class="k">{k}</tspan>'
                   '<tspan class="d">:{dd}</tspan><tspan class="v">{v}</tspan>'.format(
                       x=INFO_X, y=y, k=escape(key), dd=dots(key, value), v=escape(value)))
    out.append("</text>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    stats_path = os.path.join(here, "stats.json")
    with open(stats_path) as f:
        stats = json.load(f)

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            stats = fetch_stats(token)
            with open(stats_path, "w") as f:
                json.dump(stats, f, indent=2)
                f.write("\n")
        except Exception as e:  # keep yesterday's numbers rather than failing the card
            print("Stats fetch failed, using saved stats:", e)

    with open(os.path.join(here, "ascii.txt")) as f:
        art = f.read().rstrip("\n").split("\n")

    rows = info_rows(stats, dt.date.today())
    for theme in THEMES:
        with open(os.path.join(here, theme + "_mode.svg"), "w") as f:
            f.write(render(theme, art, rows))
    print("Wrote cards with", stats)


if __name__ == "__main__":
    main()
