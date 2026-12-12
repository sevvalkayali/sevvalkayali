"""GitHub profil README'si icin SVG kartlari uretir (assets/ klasorune)."""
import datetime as dt
import hashlib
import json
import math
import os
import sys
import urllib.request
from html import escape

# ====== SADECE BU BOLUMU DUZENLE ======
USERNAME = "sevvalkayali"
LOG = [  # (etiket, metin) - en ustteki HEAD olur
    ("now", "IT & Software Dev · Workflow & APIs"),
    ("game", "cozy mystery game (in progress)"),
    ("stack", "C# · SQL · Python · PHP, Unity, Postman (beginner)"),
    ("honors", "TÜBİTAK project coordinator · 3rd in department"),
    ("abroad", "Erasmus+ Cybersecurity & CCNA · UITM Rzeszów, PL"),
    ("edu", "Information Systems Eng. · Burdur MAKÜ"),
    ("init", "Alaşehir Science High School"),
    ("langs", "TR · EN (YDS 81.25, 2026) · JP (beginner)"),
]
NEXT = "databases / data analysis · indie game dev"
# ======================================

BG, BAR, LINE = "#130d20", "#1b1430", "#2c2147"
TEXT, DIM, PINK, MINT, BLUE = "#ece6fa", "#9d91b8", "#f28cc4", "#7ee0c0", "#7cc4fa"
VIOLET = "#b792f0"
SHADES = ["#22193a", "#3b2a66", "#5b3f99", "#8660cc", "#b792f0", "#dcc6ff"]
W = 840

QUERY = """query($login:String!){user(login:$login){
 id
 pullRequests{totalCount}
 contributionsCollection{totalCommitContributions contributionCalendar{totalContributions
   weeks{contributionDays{contributionCount date}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
   totalCount nodes{name stargazerCount languages(first:10){edges{size node{name}}}}}}}"""


def gql(query, variables):
    body = json.dumps({"query": query, "variables": variables})
    req = urllib.request.Request(
        "https://api.github.com/graphql", body.encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if "errors" in res:
        sys.exit(res["errors"])
    return res["data"]


def fetch():
    login = os.environ["GITHUB_REPOSITORY_OWNER"]
    u = gql(QUERY, {"login": login})["user"]
    total_commits = 0
    for repo in u["repositories"]["nodes"]:
        ref = gql("""query($o:String!,$n:String!,$a:ID!){repository(owner:$o,name:$n){
          defaultBranchRef{target{... on Commit{history(author:{id:$a}){totalCount}}}}}}""",
                  {"o": login, "n": repo["name"], "a": u["id"]})["repository"]["defaultBranchRef"]
        if ref:
            total_commits += ref["target"]["history"]["totalCount"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        edges = repo["languages"]["edges"]
        total = sum(e["size"] for e in edges)
        main = {e["node"]["name"]: e["size"] / total for e in edges if e["size"] >= total * 0.10}
        for name, share in main.items():  # her repo esit agirlikta
            langs[name] = langs.get(name, 0) + share / sum(main.values())
    return {
        "days": [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]],
        "total": cal["totalContributions"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "prs": u["pullRequests"]["totalCount"],
        "langs": langs,
        "commits": total_commits,
        "year_commits": u["contributionsCollection"]["totalCommitContributions"],
    }


def text(x, y, s, fill=TEXT, size=12, extra=""):
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" {extra}>{escape(str(s))}</text>'


def window(x, w, h, title):
    dots = "".join(f'<circle cx="{x+16+i*14}" cy="17" r="4.5" fill="{c}"/>'
                   for i, c in enumerate((VIOLET, SHADES[3], SHADES[2])))
    return (f'<rect x="{x+.5}" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" stroke="{LINE}"/>'
            f'<path d="M{x+1} 34V11Q{x+1} 1 {x+11} 1H{x+w-11}Q{x+w-1} 1 {x+w-1} 11V34Z" fill="{BAR}"/>'
            + dots + text(x + w / 2, 21, title, DIM, 12, 'text-anchor="middle"'))


def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'font-family="Consolas, Menlo, monospace">{body}</svg>')


def streaks(days):
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    current = 0
    rest = days if days[-1][1] else days[:-1]  # bugun henuz bos olabilir
    for _, c in reversed(rest):
        if not c:
            break
        current += 1
    return current, best


def contributions_card(d):
    days = d["days"]
    first = dt.date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7  # satirlar Pazar'dan baslar
    peak = max(c for _, c in days) or 1
    body = window(0, W, 212, "contributions.sh")
    last_month, last_x = None, -99
    for i, (date, c) in enumerate(days):
        col, row = divmod(i + pad, 7)
        x, y = 44 + col * 14.4, 66 + row * 13
        level = 0 if not c else min(5, math.ceil(5 * c / peak))
        body += f'<rect x="{x:.1f}" y="{y}" width="11" height="11" rx="2.5" fill="{SHADES[level]}"/>'
        month = dt.date.fromisoformat(date).strftime("%b")
        if month != last_month and x - last_x > 28:
            body += text(f"{x:.1f}", 56, month, DIM, 10)
            last_x = x
        last_month = month
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body += text(14, 75 + row * 13, name, DIM, 10)
    current, best = streaks(days)
    top_date, top = max(days, key=lambda x: x[1])
    top_label = dt.date.fromisoformat(top_date).strftime("%b %d")
    body += text(44, 188, f'{d["total"]} contributions in the last year · streak {current}d (best {best}d) '
                          f'· top day {top_label} ({top})', TEXT, 11)
    body += text(652, 188, "Less", DIM, 10)
    for i, c in enumerate(SHADES):
        body += f'<rect x="{682+i*15}" y="179" width="11" height="11" rx="2.5" fill="{c}"/>'
    body += text(776, 188, "More", DIM, 10)
    return svg(212, body)


def gitlog_card(w=500, h=466):
    kinds = {"now": MINT, "game": PINK, "stack": BLUE, "honors": VIOLET, "abroad": PINK, "edu": MINT, "init": BLUE, "langs": VIOLET}
    body = window(0, w, h, "git log --graph")
    body += text(20, 62, f"$ git log --author={USERNAME}", DIM, 12)
    body += f'<path d="M28 88V{88+(len(LOG)-1)*40}" stroke="{SHADES[2]}" stroke-width="2"/>'
    for i, (kind, message) in enumerate(LOG):
        y = 88 + i * 40
        digest = hashlib.sha1(message.encode()).hexdigest()[:7]
        color = kinds.get(kind, TEXT)
        body += f'<circle cx="28" cy="{y}" r="5.5" fill="{BG}" stroke="{color}" stroke-width="2.5"/>'
        body += text(46, y + 1, digest, VIOLET, 11)
        if i == 0:
            body += text(102, y + 1, "(HEAD -> main)", PINK, 11, 'font-weight="bold"')
        body += (f'<text x="46" y="{y+17}" font-size="13"><tspan fill="{color}" font-weight="bold">{escape(kind)}:</tspan>'
                 f'<tspan fill="{TEXT}"> {escape(message)}</tspan></text>')
    body += f'<path d="M20 410H{w-20}" stroke="{LINE}" stroke-dasharray="3 3"/>'
    body += text(20, 432, "$ git checkout -b next", DIM, 12)
    body += text(20, 450, f"# {NEXT}", MINT, 12)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="Consolas, Menlo, monospace">{body}</svg>')


def stats_card(d):
    total = sum(d["langs"].values()) or 1
    top = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    items = top[:6]
    if len(top) > 6:
        items = top[:5] + [("Other", sum(v for _, v in top[5:]))]
    colors = [VIOLET, PINK, BLUE, MINT, SHADES[3], SHADES[5]]
    h = 190 + len(items) * 24
    body = window(0, W, h, "htop")
    meters = [[("repos", d["repos"], VIOLET), ("stars", d["stars"], PINK)],
              [("commits", d["commits"], BLUE), ("last 12mo", d["year_commits"], MINT)],
              [("pull reqs", d["prs"], PINK), ("active days", sum(1 for _, c in d["days"] if c), VIOLET)]]
    for col, pair in enumerate(meters):
        for row, (label, value, color) in enumerate(pair):
            x, y = 24 + col * 272, 62 + row * 22
            body += text(x, y, label, DIM, 13) + text(x + 96, y, "[", TEXT, 13)
            body += text(x + 224, y, value, color, 13, 'text-anchor="end" font-weight="bold"') + text(x + 228, y, "]", TEXT, 13)
            body += text(x + 108, y, "|" * min(10, len(str(value)) * 3), color, 13)
    body += f'<rect x="12" y="102" width="{W-24}" height="24" rx="3" fill="{SHADES[2]}"/>'
    for x, label in ((24, "PID"), (90, "LANGUAGE"), (300, "USAGE (public repos)"), (744, "CPU%")):
        body += text(x, 118, label, TEXT, 12, 'font-weight="bold"')
    biggest = max((v for _, v in items), default=1) or 1
    for i, ((name, size), color) in enumerate(zip(items, colors)):
        y = 148 + i * 24
        filled = max(1, round(52 * size / biggest))
        body += text(24, y, 1001 + i, DIM) + text(90, y, name, color, 13)
        body += (f'<text x="300" y="{y}" font-size="12" textLength="420" lengthAdjust="spacingAndGlyphs">'
                 f'<tspan fill="{color}">{"|"*filled}</tspan><tspan fill="{SHADES[1]}">{"|"*(52-filled)}</tspan></text>')
        body += text(780, y, f"{100*size/total:.1f}", TEXT, 12, 'text-anchor="end"')
    y = h - 16
    x = 24
    for key, label in (("F1", "Help"), ("F5", "Tree"), ("F6", "SortBy"), ("F10", "Quit")):
        body += text(x, y, key, TEXT, 11) + f'<rect x="{x+24}" y="{y-12}" width="56" height="16" fill="{SHADES[2]}"/>'
        body += text(x + 28, y, label, TEXT, 11)
        x += 96
    return svg(h, body)


if __name__ == "__main__":
    data = fetch()
    os.makedirs("assets", exist_ok=True)
    cards = {"contributions": contributions_card(data), "gitlog": gitlog_card(), "stats": stats_card(data)}
    for name, out in cards.items():
        with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
            f.write(out)