"""Builds the animated pixel-square SVG cards for the profile README.
Palette matches JenerOS / jener.dev (copper on warm brown, cream text).
Runs daily in GitHub Actions; needs only Python + Pillow."""
import hashlib, io, json, os, re, urllib.request
from datetime import date
from PIL import Image

USER = "PrimeExtremo"
NAME = "JENER"
TAGLINE = "I build home servers, security tools & sites"
SITE = "jener.dev"
COMMITS = [  # (message, when) -- newest first; edit freely
    ("shipping JenerOS, a cute all-in-one home server OS", "today"),
    ("launched JenerScouts: security news in plain English", "this month"),
    ("put UmbrelOS 2.0 on the Home Assistant Green eMMC", "oct 2026"),
    ("built client websites: ARVEY.CO, SD.COM, GCC.COM", "sep 2026"),
    ("made an IT shop game for fun", "oct 2026"),
    ("init: hello, I'm Jener", "2023"),
]
STACK = ["JavaScript", "TypeScript", "HTML/CSS", "Python", "PowerShell", "Linux", "Docker", "Git"]
LINKS = ["jener.dev", "JenerOS", "JenerScouts"]

W = 840
CREAM, SOFT, CARD, LINE = "#f6f1e7", "#b3b0a4", "#2b241c", "#3a3027"
CU = ["#2b241c", "#5c3322", "#a6492b", "#d97757", "#ffd9c4"]  # empty -> brightest copper
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
OUT = "cards"

CSS = f"""
text{{fill:{CREAM}}} .s{{fill:{SOFT}}} .a{{fill:{CU[3]}}}
.in{{opacity:0;animation:in .6s ease forwards}}
@keyframes in{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
.tw{{animation:tw 3.2s ease-in-out infinite}}
@keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.bl{{animation:bl 1s steps(1) infinite}} @keyframes bl{{50%{{opacity:0}}}}
.gl{{animation:gl 4s ease-in-out infinite}}
@keyframes gl{{0%,70%,100%{{fill:{CU[2]}}}80%{{fill:{CU[4]}}}}}
.sc{{animation:sc 4.5s linear infinite}} @keyframes sc{{from{{transform:translateY(-40px)}}to{{transform:translateY(300px)}}}}
.ty{{animation:ty 2.4s steps(44) .8s both}} @keyframes ty{{from{{width:0}}}}
.gr{{transform-box:fill-box;transform-origin:bottom;animation:gr 5s ease-in-out infinite}}
@keyframes gr{{0%{{transform:scaleY(0)}}25%,85%{{transform:scaleY(1)}}100%{{transform:scaleY(0)}}}}
.wv{{animation:wv 6s ease-in-out infinite}}
@keyframes wv{{0%,20%,100%{{filter:none}}8%{{filter:brightness(1.9)}}}}
.pu{{transform-box:fill-box;transform-origin:center;animation:pu 1.6s ease-in-out infinite}}
@keyframes pu{{50%{{transform:scale(1.35)}}}}
"""

def get(url, js=True):
    req = urllib.request.Request(url, headers={"User-Agent": "readme-cards"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    data = urllib.request.urlopen(req, timeout=30).read()
    return json.loads(data) if js else data

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def svg(h, body, title):  # transparent background: blends into GitHub's page
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'font-family="{FONT}"><title>{title}</title><style>{CSS}</style>{body}</svg>')

def label(x, y, name, cmd=""):
    return (f'<rect class="pu" x="{x}" y="{y-10}" width="10" height="10" fill="{CU[3]}"/>'
            f'<text x="{x+18}" y="{y}" font-size="15" font-weight="700">{name}</text>'
            f'<text class="s" x="{x+26+len(name)*9}" y="{y}" font-size="13">{esc(cmd)}</text>')

GLYPHS = {
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}

def header():
    img = Image.open(io.BytesIO(get(f"https://github.com/{USER}.png?size=200", js=False))).convert("RGB")
    g, px, ox, oy = 44, 6, 30, 14
    img = img.resize((g, g), Image.LANCZOS)
    bg = img.getpixel((2, 2))
    body = []
    for y in range(g):
        for x in range(g):
            rgb = img.getpixel((x, y))
            if sum(abs(a - b) for a, b in zip(rgb, bg)) < 40: continue
            v = sum(rgb) // 3
            c = CU[1 + min(3, v * 4 // 256)]
            d = (x * 0.9 + y) * 0.035  # diagonal shimmer wave
            body.append(f'<rect class="tw" style="animation-delay:{d:.2f}s" x="{ox+x*px}" y="{oy+y*px}" '
                        f'width="{px-1}" height="{px-1}" fill="{c}"/>')
    body.append(f'<clipPath id="pc"><rect x="{ox}" y="{oy}" width="{g*px}" height="{g*px}"/></clipPath>'
                f'<g clip-path="url(#pc)"><rect class="sc" x="{ox}" y="{oy}" width="{g*px}" height="18" '
                f'fill="{CU[4]}" opacity=".12"/></g>')
    tx, s = 330, 14
    for i, ch in enumerate(NAME):
        for r, row in enumerate(GLYPHS.get(ch, GLYPHS["E"])):
            for c, bit in enumerate(row):
                if bit == "1":
                    d = 0.3 + i * 0.15 + r * 0.03
                    body.append(f'<g class="in" style="animation-delay:{d:.2f}s"><rect class="gl" '
                                f'style="animation-delay:{i*0.25+c*0.05:.2f}s" x="{tx+i*6*s+c*s}" y="{50+r*s}" '
                                f'width="{s-2}" height="{s-2}" fill="{CU[3]}"/></g>')
    tw = len(TAGLINE) * 9.6
    body.append(f'<clipPath id="tc"><rect class="ty" x="{tx}" y="172" width="{tw:.0f}" height="30"/></clipPath>'
                f'<text clip-path="url(#tc)" x="{tx}" y="192" font-size="16" font-weight="700">{esc(TAGLINE)}</text>'
                f'<rect class="bl" x="{tx+tw+4:.0f}" y="178" width="9" height="17" fill="{CU[3]}"/>')
    body.append(f'<rect class="pu" x="{tx}" y="220" width="8" height="8" fill="{CU[3]}"/>'
                f'<text class="s" x="{tx+16}" y="229" font-size="13">@{USER} · {SITE}</text>')
    return svg(290, "".join(body), f"{NAME}")

def about():
    body, y = [label(20, 30, "about", "git log --graph")], 70
    n = len(COMMITS)
    for i, (msg, when) in enumerate(COMMITS):
        h = hashlib.sha1(msg.encode()).hexdigest()[:7]
        d = 0.3 + i * 0.35
        if i < n - 1:
            body.append(f'<rect class="in" style="animation-delay:{d:.2f}s" x="27" y="{y+6}" width="3" height="30" fill="{CU[2]}"/>')
        head = f'<tspan class="a">(HEAD → main) </tspan>' if i == 0 else ""
        dot = 'class="pu" ' if i == 0 else ""
        body.append(f'<g class="in" style="animation-delay:{d:.2f}s">'
                    f'<rect {dot}x="21" y="{y-8}" width="15" height="15" fill="{CU[3]}"/>'
                    f'<text x="52" y="{y+4}" font-size="14"><tspan class="s">{h} </tspan>{head}{esc(msg)}</text>'
                    f'<text class="s" x="{W-20}" y="{y+4}" text-anchor="end" font-size="12">{when}</text></g>')
        y += 36
    return svg(y - 10, "".join(body), "about")

def stack():
    body = [label(20, 30, "stack", f"ls ~/stack | wc -l   {len(STACK)}")]
    cw = (W - 40) // 4
    for i, t in enumerate(STACK):
        x, y = 20 + (i % 4) * cw, 52 + (i // 4) * 60
        body.append(f'<g class="in" style="animation-delay:{0.2+i*0.1:.2f}s">'
                    f'<rect x="{x}" y="{y}" width="{cw-12}" height="48" rx="6" fill="{CARD}" stroke="{LINE}"/>'
                    f'<rect class="gl" style="animation-delay:{i*0.5:.1f}s" x="{x+14}" y="{y+16}" width="16" height="16" fill="{CU[2]}"/>'
                    f'<text x="{x+42}" y="{y+29}" font-size="14">{t}</text></g>')
    return svg(52 + ((len(STACK) + 3) // 4) * 60, "".join(body), "stack")

def contributions():
    html = get(f"https://github.com/users/{USER}/contributions", js=False).decode()
    tips = {m[0]: m[1] for m in re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)<', html)}
    days = []
    for d, i, lvl in re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)" data-level="(\d)"', html):
        m = re.match(r"(\d+) contribution", tips.get(i, ""))
        days.append((d, int(m.group(1)) if m else 0, int(lvl)))
    return sorted(days)

def streaks(days):
    cur = best = run = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    today = date.today().isoformat()
    for d, n, _ in reversed(days):
        if d > today: continue
        if n: cur += 1
        elif d != today: break
    return cur, best

def stats_and_streak(days):
    u = get(f"https://api.github.com/users/{USER}")
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100")
    langs = {}
    for r in repos:
        if r.get("language"): langs[r["language"]] = langs.get(r["language"], 0) + 1
    total = sum(n for _, n, _ in days)
    cur, best = streaks(days)
    nums = [("contribs", total), ("repos", u["public_repos"]), ("stars", sum(r["stargazers_count"] for r in repos)),
            ("followers", u["followers"]), ("streak", cur)]
    mx = max(v for _, v in nums) or 1
    body = [label(20, 30, "stats", "cat ~/.github")]
    for i, (k, v) in enumerate(nums):
        x, hgt = 30 + i * 80, max(1, round(v / mx * 8))
        body.append(f'<g class="gr" style="animation-delay:{i*0.2:.1f}s">')
        for b in range(8):
            body.append(f'<rect x="{x}" y="{160-b*13}" width="50" height="10" '
                        f'fill="{CU[min(4, 2 + b * 3 // 8)] if b < hgt else CU[0]}"/>')
        body.append('</g>')
        body.append(f'<text x="{x+25}" y="190" text-anchor="middle" font-size="14" font-weight="700">{v}</text>'
                    f'<text class="s" x="{x+25}" y="206" text-anchor="middle" font-size="11">{k}</text>')
    body.append(label(460, 30, "languages"))
    tot = sum(langs.values()) or 1
    for i, (l, n) in enumerate(sorted(langs.items(), key=lambda t: -t[1])[:5]):
        y, cells = 60 + i * 28, max(1, round(n / tot * 20))
        for c in range(20):
            on = c < cells
            body.append(f'<rect class="{"in" if on else ""}" style="animation-delay:{0.3+i*0.2+c*0.04:.2f}s" '
                        f'x="{460+c*13}" y="{y}" width="10" height="14" fill="{CU[3] if on else CU[0]}"/>')
        body.append(f'<text class="s" x="{735}" y="{y+12}" font-size="12">{l}</text>')
    stats = svg(220, "".join(body), "stats")

    body = [label(20, 30, "streak", f"{total} contributions this year")]
    if days:
        start = date.fromisoformat(days[0][0])
        for d, n, lvl in days:
            off = (date.fromisoformat(d) - start).days + start.isoweekday() % 7
            col = off // 7
            x, y = 20 + col * 15, 50 + (off % 7) * 15
            body.append(f'<rect class="wv" style="animation-delay:{col*0.06:.2f}s" x="{x}" y="{y}" width="12" '
                        f'height="12" rx="2" fill="{CU[lvl]}"><title>{d}: {n}</title></rect>')
    body.append(f'<text x="20" y="175" font-size="14" font-weight="700">{cur} days</text>'
                f'<text class="s" x="100" y="175" font-size="12">current streak</text>'
                f'<text x="250" y="175" font-size="14" font-weight="700">{best} days</text>'
                f'<text class="s" x="330" y="175" font-size="12">longest streak</text>'
                f'<text class="s" x="{W-20}" y="175" text-anchor="end" font-size="11">updated {date.today()}</text>')
    return stats, svg(190, "".join(body), "streak")

def links():
    body = [label(20, 30, "links")]
    for i, t in enumerate(LINKS):
        body.append(f'<rect class="gl" style="animation-delay:{i*0.6:.1f}s" x="{20+i*190}" y="48" width="12" height="12" fill="{CU[2]}"/>'
                    f'<text x="{40+i*190}" y="59" font-size="14">{t}</text>')
    return svg(72, "".join(body), "links")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    days = contributions()
    st, sk = stats_and_streak(days)
    for name, s in [("header", header()), ("about", about()), ("stack", stack()),
                    ("stats", st), ("streak", sk), ("links", links())]:
        open(f"{OUT}/{name}.svg", "w", encoding="utf-8").write(s)
    print("cards written")
