import datetime as dt
import json
import os
import sys
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

USER = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GH_USER", "LeLagoon")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "terminal.svg")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

try: 
    import ssl, certifi
    SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CTX = None

def api(url, body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "terminal-svg"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20, context=SSL_CTX) as r:
        return json.load(r)

def last_commit_time():
    """Time of the user's most recent commit (author filter skips the bot's commits)."""
    try:
        r = api(f"https://api.github.com/search/commits?q=author:{USER}&sort=committer-date&order=desc&per_page=1")
        iso = r["items"][0]["commit"]["committer"]["date"]
        return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
    except Exception as e:
        print("last commit unavailable, using now:", e, file=sys.stderr)
        return None


def fetch_stats():
    user = api(f"https://api.github.com/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r.get("fork")]
    langs = Counter(r["language"] for r in own if r.get("language"))
    commits = None
    if TOKEN:
        try:
            q = {"query": "query($l:String!){user(login:$l){contributionsCollection"
                          "{totalCommitContributions restrictedContributionsCount}}}",
                 "variables": {"l": USER}}
            c = api("https://api.github.com/graphql", q)["data"]["user"]["contributionsCollection"]
            commits = c["totalCommitContributions"] + c["restrictedContributionsCount"]
        except Exception as e:
            print("commit count unavailable:", e, file=sys.stderr)
    return {
        "login": user["login"],
        "repos": user["public_repos"],
        "followers": user["followers"],
        "following": user["following"],
        "stars": sum(r["stargazers_count"] for r in own),
        "forks": sum(r["forks_count"] for r in own),
        "joined": user["created_at"][:10],
        "last_commit": last_commit_time(),
        "langs": langs.most_common(4),
        "commits": commits,
    }

FONT = {
    "J": ["     ██╗", "     ██║", "     ██║", "██   ██║", "╚█████╔╝", " ╚════╝ "],
    "A": [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
    "I": ["██╗", "██║", "██║", "██║", "██║", "╚═╝"],
    "D": ["██████╗ ", "██╔══██╗", "██║  ██║", "██║  ██║", "██████╔╝", "╚═════╝ "],
    "U": ["██╗   ██╗", "██║   ██║", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "G": [" ██████╗ ", "██╔════╝ ", "██║  ███╗", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "L": ["██╗     ", "██║     ", "██║     ", "██║     ", "███████╗", "╚══════╝"],
    " ": ["   "] * 6,
}
WORD = "JAI DUGAL"

LANG_COLORS = {
    "Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "HTML": "#e34c26", "CSS": "#563d7c", "Java": "#b07219", "C++": "#f34b7d",
    "C": "#555555", "C#": "#178600", "Go": "#00ADD8", "Rust": "#dea584",
    "Swift": "#F05138", "Kotlin": "#A97BFF", "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89e051", "Ruby": "#701516", "Lua": "#000080", "GDScript": "#355570",
}

TW = 830
MX, MT, MB = 8, 8, 26
W = TW - 2 * MX
PAD_X, TOP = 15, 48
LH = 19
CW = (W - 2 * PAD_X) / 80
FS = round(CW * 1.65, 1)
H = 21 * LH + TOP + 6
TH = H + MT + MB
T = 20.0
FADE = T - 0.7
T = 20.0
FADE = T - 0.7

FG, DIM, GREEN, BLUE, ORANGE, YELLOW = "#d4d4d4", "#8b8b8b", "#5af78e", "#57c7ff", "#ffa82e", "#f3f99d"

css_rules, keyframes = [], {}


def pct(t):
    return f"{max(0.0, min(100.0, t / T * 100)):.3f}"


def appear(t, slide=None):
    """Class that hides an element until time t (looped), then fades it at the end."""
    key = (round(t, 3), slide)
    if key not in keyframes:
        name = f"a{len(keyframes)}"
        if slide:
            dx, dy = slide
            start, end = t, t + 0.28
            frames = (f"0%,{pct(start)}%{{opacity:0;transform:translate({dx}px,{dy}px)}}"
                      f"{pct(end)}%,{pct(FADE)}%{{opacity:1;transform:translate(0,0)}}"
                      f"100%{{opacity:0;transform:translate(0,0)}}")
        else:
            frames = (f"0%,{pct(t)}%{{opacity:0}}"
                      f"{float(pct(t)) + 0.01:.3f}%,{pct(FADE)}%{{opacity:1}}100%{{opacity:0}}")
        keyframes[key] = name
        css_rules.append(f"@keyframes {name}{{{frames}}}")
        css_rules.append(f".{name}{{animation:{name} {T}s linear infinite}}")
    return keyframes[key]


def text(x, y, s, fill=FG, cls="", weight=None, fixed=True):
    """Text pinned to the terminal grid (textLength keeps fallback fonts aligned)."""
    if not s:
        return ""
    attrs = f'x="{x:.1f}" y="{y:.1f}" fill="{fill}"'
    if fixed and len(s) > 1:
        attrs += f' textLength="{len(s) * CW:.1f}" lengthAdjust="spacing"'
    if cls:
        attrs += f' class="{cls}"'
    if weight:
        attrs += f' font-weight="{weight}"'
    return f"<text {attrs}>{escape(s)}</text>"


def row_y(row):
    return TOP + row * LH + LH * 0.72


def col_x(col):
    return PAD_X + col * CW


def box_path(ch, x, y, w, h):
    """Draw the 'shadow' box-drawing glyphs as lines so they line up in any font."""
    cx, cy, r, b = x + w / 2, y + h / 2, x + w, y + h
    seg = {
        "═": f"M{x},{cy}H{r}", "║": f"M{cx},{y}V{b}",
        "╗": f"M{x},{cy}H{cx}V{b}", "╔": f"M{r},{cy}H{cx}V{b}",
        "╝": f"M{x},{cy}H{cx}V{y}", "╚": f"M{r},{cy}H{cx}V{y}",
    }
    return seg.get(ch, "")


def build(stats, now):
    out = []
    prompt = "jai@Jais-MacBook-Pro ~ % "
    pc = len(prompt)

    login_time = stats.get("last_commit") or now
    out.append(text(col_x(0), row_y(0), login_time.strftime("Last login: %a %b %d %H:%M:%S on ttys000")))
    out.append(text(col_x(0), row_y(1), prompt))

    cmd, t, gaps = "whoami", 1.1, [0.0, 0.17, 0.11, 0.19, 0.09, 0.15]
    type_times = []
    for i, ch in enumerate(cmd):
        t += gaps[i]
        type_times.append(t)
        out.append(text(col_x(pc + i), row_y(1), ch, cls=appear(t), fixed=False))
    t_enter = t + 0.45

    frames = [f"0%{{transform:translateX(0);opacity:1}}"]
    for i, tt in enumerate(type_times):
        frames.append(f"{pct(tt)}%{{transform:translateX({i * CW:.1f}px)}}")
        frames.append(f"{float(pct(tt)) + 0.01:.3f}%{{transform:translateX({(i + 1) * CW:.1f}px)}}")
    frames.append(f"{pct(t_enter)}%{{opacity:1;transform:translateX({len(cmd) * CW:.1f}px)}}")
    frames.append(f"{float(pct(t_enter)) + 0.01:.3f}%,100%{{opacity:0;transform:translateX({len(cmd) * CW:.1f}px)}}")
    css_rules.append("@keyframes cur1{" + "".join(frames) + "}")
    css_rules.append(f".cur1{{animation:cur1 {T}s linear infinite}}")
    out.append(f'<g class="cur1"><rect class="blink" x="{col_x(pc):.1f}" y="{TOP + LH + 2}" '
               f'width="{CW:.1f}" height="{LH - 3}" fill="{FG}"/></g>')

    art_row0, art_col0 = 3, 2
    col = art_col0
    t_art = t_enter + 0.25
    li = 0
    for letter in WORD:
        glyph = FONT[letter]
        width = len(glyph[0])
        if letter != " ":
            blocks, lines = [], []
            for r, line in enumerate(glyph):
                y = TOP + (art_row0 + r) * LH
                run = None 
                for c, ch in enumerate(line + " "):
                    x = col_x(col + c)
                    if ch == "█":
                        run = run if run is not None else x
                        continue
                    if run is not None:
                        blocks.append(f'<rect x="{run:.1f}" y="{y:.1f}" width="{x - run:.1f}" height="{LH + 0.5:.1f}"/>')
                        run = None
                    if ch.strip():
                        lines.append(box_path(ch, x, y, CW, LH))
            cls = appear(t_art + li * 0.09)
            out.append(f'<g class="{cls}">'
                       f'<path d="{"".join(lines)}" stroke="#7a7a7a" stroke-width="1.6" fill="none"/>'
                       f'<g fill="#e8e8e8">{"".join(blocks)}</g></g>')
            li += 1
        col += width
    art_w = (col - art_col0) * CW

    t_stats = t_art + li * 0.09 + 0.5
    rows = []
    rows.append([(0, f"{stats['login']}", ORANGE, "bold"), (len(stats['login']), "@github", FG, None)])
    rows.append([(0, "-" * (len(stats["login"]) + 7), DIM, None)])
    rows.append([(0, "Repos", BLUE, "bold"), (11, str(stats["repos"]), FG, None),
                 (24, "Stars", BLUE, "bold"), (35, str(stats["stars"]), FG, None)])
    rows.append([(0, "Followers", BLUE, "bold"), (11, str(stats["followers"]), FG, None),
                 (24, "Following", BLUE, "bold"), (35, str(stats["following"]), FG, None)])
    rows.append([(0, "Joined", BLUE, "bold"), (11, stats["joined"], FG, None)])
    rows.append("LANGS")

    stats_row0 = 10
    for i, r in enumerate(rows):
        y = row_y(stats_row0 + i)
        cls = appear(t_stats + i * 0.14)
        if r == "LANGS":
            parts = [text(col_x(0), y, "Languages", BLUE, weight="bold")]
            total = sum(n for _, n in stats["langs"]) or 1
            bx, bw = col_x(11), CW * 36
            for name, n in stats["langs"]:
                w = bw * n / total
                parts.append(f'<rect x="{bx:.1f}" y="{y - 10:.1f}" width="{max(w - 2, 1):.1f}" height="11" rx="2" '
                             f'fill="{LANG_COLORS.get(name, "#9e9e9e")}"/>')
                bx += w
            legend = "  ".join(f"{name} {n * 100 // total}%" for name, n in stats["langs"])
            parts.append(text(col_x(11), row_y(stats_row0 + i + 1), legend, DIM, fixed=False))
            out.append(f'<g class="{cls}">{"".join(parts)}</g>')
        else:
            seg = "".join(text(col_x(c), y, s, f, weight=w) for c, s, f, w in r)
            out.append(f'<g class="{cls}">{seg}</g>')

    t_sw = t_stats + len(rows) * 0.14
    sw_row = stats_row0 + len(rows) + 1
    sw = "".join(f'<rect x="{col_x(i * 3):.1f}" y="{TOP + sw_row * LH + 3}" width="{CW * 3:.1f}" height="{LH - 6}" fill="{c}"/>'
                 for i, c in enumerate(["#4d4d4d", "#ff5c57", GREEN, YELLOW, BLUE, ORANGE, "#9aedfe", FG]))
    out.append(f'<g class="{appear(t_sw)}">{sw}</g>')

    t_end = t_sw + 0.5
    end_row = sw_row + 2
    out.append(f'<g class="{appear(t_end)}">{text(col_x(0), row_y(end_row), prompt)}'
               f'<rect class="blink" x="{col_x(pc):.1f}" y="{TOP + end_row * LH + 2}" width="{CW:.1f}" '
               f'height="{LH - 3}" fill="{FG}"/></g>')
    return "\n".join(out), art_w


def svg(stats):
    now = dt.datetime.now()
    body, art_w = build(stats, now)
    x0 = col_x(2)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{TW}" height="{TH}" viewBox="0 0 {TW} {TH}" role="img" aria-label="Terminal running whoami: Jai Dugal, GitHub stats for {escape(stats['login'])}">
<defs>
  <filter id="shadow" x="-20%" y="-20%" width="140%" height="150%">
    <feDropShadow dx="0" dy="22" stdDeviation="20" flood-color="#000" flood-opacity="0.55"/>
    <feDropShadow dx="0" dy="4" stdDeviation="4" flood-color="#000" flood-opacity="0.35"/>
  </filter>
  <clipPath id="win"><rect width="{W}" height="{H}" rx="12"/></clipPath>
</defs>
<style>
  text{{font-family:"SF Mono",SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono","DejaVu Sans Mono",monospace;font-size:{FS}px;white-space:pre}}
  .blink{{animation:blink 1.1s steps(1) infinite}}
  @keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
  {"".join(css_rules)}
  @media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}
</style>
<g transform="translate({MX},{MT})">
<rect width="{W}" height="{H}" rx="12" fill="#1e1e1e" filter="url(#shadow)"/>
<g clip-path="url(#win)">
  <rect width="{W}" height="{H}" fill="#1e1e1e"/>
  <rect width="{W}" height="36" fill="#2b2b2b"/>
  <rect y="36" width="{W}" height="1" fill="#141414"/>
  <circle cx="22" cy="18" r="6.5" fill="#ff5f57"/>
  <circle cx="42" cy="18" r="6.5" fill="#febc2e"/>
  <circle cx="62" cy="18" r="6.5" fill="#28c840"/>
  <g transform="translate(82,11)">
    <path d="M0 2.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2z" fill="#5ac8fa"/>
    <text x="24" y="12" fill="#bdbdbd" font-weight="bold" style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;font-size:13px;letter-spacing:0">jai — -zsh — 80×24</text>
  </g>
  {body}
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="#5a5a5a" stroke-opacity="0.7"/>
</g>
</svg>
'''


if __name__ == "__main__":
    try:
        stats = fetch_stats()
    except Exception as e:
        sys.exit(f"could not fetch GitHub stats for {USER}: {e}")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg(stats))
    print(f"wrote {os.path.abspath(OUT)}  ({stats})")
