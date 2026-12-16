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
LINKS = ["jener.dev", "JenerOS", "JenerScouts"]

# 9x7 pixel icons: '#' copper, '+' light copper, 'o' cream, '.' empty
ICONS = {
    "JavaScript": ["#########", "#########", "####ooooo", "#####o#o#", "#####o#oo", "###o#o##o", "####o#ooo"],
    "TypeScript": ["#########", "#########", "#ooo#ooo#", "##o##o###", "##o##ooo#", "##o####o#", "##o##ooo#"],
    "HTML/CSS":   [".....#...", "..#..##..", ".#..#..#.", "#...#...#", ".#..#..#.", "..##..#..", "...#....."],
    "Python":     ["..####...", "..#.##...", "######.o.", "#####.ooo", ".#.oooooo", "...oo.o..", "...oooo.."],
    "PowerShell": ["#########", "#o#######", "##o######", "###o#####", "##o######", "#o##ooo##", "#########"],
    "Linux":      ["...###...", "..#o#o#..", "..##+##..", ".##ooo##.", "##ooooo##", ".#ooooo#.", ".++...++."],
    "Docker":     ["...+.....", ".+++++...", ".+++++..#", "########.", "#######..", ".#####...", "..###...."],
    "Git":        ["....#....", "...###...", "..#o####.", ".###o#o##", "..##o###.", "...#o##..", "....#...."],
}
STACK = list(ICONS)

W = 840
CREAM, SOFT, CARD, LINE = "#f6f1e7", "#b3b0a4", "#2b241c", "#3a3027"
CU = ["#2b241c", "#5c3322", "#a6492b", "#d97757", "#ffd9c4"]  # empty -> brightest copper
RAMP = [(0x3a, 0x1e, 0x14), (0x7a, 0x2f, 0x1c), (0xb9, 0x56, 0x2f), (0xd9, 0x77, 0x57),
        (0xe8, 0x95, 0x7a), (0xff, 0xd9, 0xc4)]
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
OUT = "cards"
BOOT = 1.7  # seconds of boot intro on the header

CSS = f"""
text{{fill:{CREAM}}} .s{{fill:{SOFT}}} .a{{fill:{CU[3]}}}
.in{{opacity:0;animation:in .6s ease forwards}}
@keyframes in{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
.tw{{animation:tw 3.2s ease-in-out infinite}}
@keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.55}}}}
.bl{{animation:bl 1s steps(1) infinite}} @keyframes bl{{50%{{opacity:0}}}}
.gl{{animation:gl 4s ease-in-out infinite}}
@keyframes gl{{0%,70%,100%{{fill:{CU[2]}}}80%{{fill:{CU[4]}}}}}
.ty{{animation:ty 2.4s steps(44) both}} @keyframes ty{{from{{width:0}}}}
.gr{{transform-box:fill-box;transform-origin:bottom;animation:gr 5s ease-in-out infinite}}
@keyframes gr{{0%{{transform:scaleY(0)}}25%,85%{{transform:scaleY(1)}}100%{{transform:scaleY(0)}}}}
.wv{{animation:wv 6s ease-in-out infinite}}
@keyframes wv{{0%,20%,100%{{filter:none}}8%{{filter:brightness(1.9)}}}}
.pu{{transform-box:fill-box;transform-origin:center;animation:pu 1.6s ease-in-out infinite}}
@keyframes pu{{50%{{transform:scale(1.35)}}}}
.bo{{animation:bo {BOOT}s ease forwards}} @keyframes bo{{0%,82%{{opacity:1}}100%{{opacity:0}}}}
.gx{{animation:gx 5s steps(1) infinite}}
@keyframes gx{{0%,88%,100%{{transform:none}}89%{{transform:translate(6px,-1px)}}90%{{transform:translate(-4px,2px)}}91%{{transform:translate(2px,0)}}92%{{transform:none}}96%{{transform:translate(-3px,0)}}97%{{transform:none}}}}
.ga{{opacity:0;animation:ga 5s steps(1) infinite}}
@keyframes ga{{0%,88%,92%,100%{{opacity:0}}89%,91%{{opacity:.7}}}}
.fl{{animation:fl 7s steps(1) infinite}}
@keyframes fl{{0%,93%,100%{{opacity:1}}94%{{opacity:.75}}95%{{opacity:1}}96%{{opacity:.85}}}}
.sw{{animation:sw 6s linear infinite}} @keyframes sw{{from{{transform:translateY(-60px)}}to{{transform:translateY(420px)}}}}
"""

def get(url, js=True):
    req = urllib.request.Request(url, headers={"User-Agent": "readme-cards"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    data = urllib.request.urlopen(req, timeout=30).read()
    return json.loads(data) if js else data

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def svg(h, body, title):
    """Transparent card + CRT scanlines + a slow copper sweep + rare flicker."""
    crt = (f'<defs><pattern id="crt" width="4" height="3" patternUnits="userSpaceOnUse">'
           f'<rect width="4" height="1" fill="#000" opacity=".28"/></pattern>'
           f'<linearGradient id="swg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CU[3]}" stop-opacity="0"/>'
           f'<stop offset=".5" stop-color="{CU[3]}" stop-opacity=".09"/><stop offset="1" stop-color="{CU[3]}" stop-opacity="0"/></linearGradient>'
           f'<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3" result="b"/>'
           f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>')
    over = (f'<rect width="{W}" height="{h}" fill="url(#crt)" pointer-events="none"/>'
            f'<rect class="sw" width="{W}" height="60" fill="url(#swg)"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'font-family="{FONT}"><title>{title}</title><style>{CSS}</style>{crt}'
            f'<g class="fl">{body}</g>{over}</svg>')

def label(x, y, name, cmd=""):
    return (f'<rect class="pu" x="{x}" y="{y-10}" width="10" height="10" fill="{CU[3]}"/>'
            f'<text x="{x+18}" y="{y}" font-size="15" font-weight="700">{name}</text>'
            f'<text class="s" x="{x+26+len(name)*9}" y="{y}" font-size="13">{esc(cmd)}</text>')

def ramp(t):  # 0..1 -> copper hex
    t = max(0.0, min(1.0, t)) * (len(RAMP) - 1)
    i = min(int(t), len(RAMP) - 2); f = t - i
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * f) for a, b in zip(RAMP[i], RAMP[i + 1]))

GLYPHS = {
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}

def header():
    body = []
    # boot intro, like the JenerOS splash
    body.append(f'<g class="bo"><text x="{W//2}" y="130" text-anchor="middle" font-size="15">'
                f'<tspan class="a">&gt;</tspan> booting jener.os</text>')
    for i in range(24):
        body.append(f'<rect class="in" style="animation-delay:{0.1+i*0.05:.2f}s;animation-duration:.15s" '
                    f'x="{W//2-24*7+i*14}" y="150" width="11" height="11" fill="{CU[3] if i < 20 else CU[4]}"/>')
    body.append('</g>')
    # portrait: finer grid, smooth copper ramp, glow, revealed top-down after boot
    img = Image.open(io.BytesIO(get(f"https://github.com/{USER}.png?size=400", js=False))).convert("RGB")
    g, px, ox, oy = 64, 4.2, 26, 10
    img = img.resize((g, g), Image.LANCZOS)
    bg = img.getpixel((2, 2))
    body.append('<g filter="url(#glow)">')
    for y in range(g):
        row = []
        for x in range(g):
            rgb = img.getpixel((x, y))
            if sum(abs(a - b) for a, b in zip(rgb, bg)) < 45: continue
            v = (0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]) / 255
            row.append(f'<rect class="tw" style="animation-delay:{(x*0.9+y)*0.03:.2f}s" x="{ox+x*px:.1f}" '
                       f'y="{oy+y*px:.1f}" width="{px-0.8:.1f}" height="{px-0.8:.1f}" fill="{ramp(v**0.8)}"/>')
        if row:
            body.append(f'<g class="in" style="animation-delay:{BOOT+y*0.018:.2f}s">{"".join(row)}</g>')
    body.append('</g>')
    # name: pixels drop in, then periodic glitch with a cream ghost copy
    tx, s = 330, 14
    def name_px(cls, color, ghost=False):
        out = []
        for i, ch in enumerate(NAME):
            for r, row in enumerate(GLYPHS.get(ch, GLYPHS["E"])):
                for c, bit in enumerate(row):
                    if bit != "1": continue
                    rect = f'x="{tx+i*6*s+c*s}" y="{50+r*s}" width="{s-2}" height="{s-2}" fill="{color}"'
                    if ghost:
                        out.append(f'<rect {rect}/>')
                    else:
                        d = BOOT + 0.3 + i * 0.15 + r * 0.03
                        out.append(f'<g class="in" style="animation-delay:{d:.2f}s"><rect class="gl" '
                                   f'style="animation-delay:{i*0.25+c*0.05:.2f}s" {rect}/></g>')
        return out
    body.append(f'<g class="ga" style="transform:translate(-5px,2px)">{"".join(name_px("", CREAM, True))}</g>')
    body.append(f'<g class="gx" filter="url(#glow)">{"".join(name_px("", CU[3]))}</g>')
    tw = len(TAGLINE) * 9.6
    body.append(f'<clipPath id="tc"><rect class="ty" style="animation-delay:{BOOT+1:.1f}s" x="{tx}" y="172" '
                f'width="{tw:.0f}" height="30"/></clipPath>'
                f'<text clip-path="url(#tc)" x="{tx}" y="192" font-size="16" font-weight="700">{esc(TAGLINE)}</text>'
                f'<g class="in" style="animation-delay:{BOOT+1:.1f}s"><rect class="bl" x="{tx+tw+4:.0f}" y="178" '
                f'width="9" height="17" fill="{CU[3]}"/></g>')
    body.append(f'<g class="in" style="animation-delay:{BOOT+1.4:.1f}s"><rect class="pu" x="{tx}" y="220" width="8" '
                f'height="8" fill="{CU[3]}"/><text class="s" x="{tx+16}" y="229" font-size="13">@{USER} · {SITE}</text></g>')
    return svg(290, "".join(body), NAME)

def about():
    body, y = [label(20, 30, "about", "git log --graph")], 70
    n = len(COMMITS)
    for i, (msg, when) in enumerate(COMMITS):
        h = hashlib.sha1(msg.encode()).hexdigest()[:7]
        d = 0.3 + i * 0.35
        if i < n - 1:
            body.append(f'<rect class="in" style="animation-delay:{d:.2f}s" x="27" y="{y+6}" width="3" height="30" fill="{CU[2]}"/>')
        head = f'<tspan class="a">(HEAD → main) </tspan>' if i == 0 else ""
        dot = 'class="pu" filter="url(#glow)" ' if i == 0 else ""
        body.append(f'<g class="in" style="animation-delay:{d:.2f}s">'
                    f'<rect {dot}x="21" y="{y-8}" width="15" height="15" fill="{CU[3]}"/>'
                    f'<text x="52" y="{y+4}" font-size="14"><tspan class="s">{h} </tspan>{head}{esc(msg)}</text>'
                    f'<text class="s" x="{W-20}" y="{y+4}" text-anchor="end" font-size="12">{when}</text></g>')
        y += 36
    return svg(y - 10, "".join(body), "about")

def icon(name, x, y, p=3.4):
    col = {"#": CU[3], "+": CU[4], "o": CREAM}
    return "".join(f'<rect x="{x+c*p:.1f}" y="{y+r*p:.1f}" width="{p-0.5:.1f}" height="{p-0.5:.1f}" fill="{col[ch]}"/>'
                   for r, row in enumerate(ICONS[name]) for c, ch in enumerate(row) if ch in col)

def stack():
    body = [label(20, 30, "stack", f"ls ~/stack | wc -l   {len(STACK)}")]
    cw = (W - 40) // 4
    for i, t in enumerate(STACK):
        x, y = 20 + (i % 4) * cw, 52 + (i // 4) * 60
        body.append(f'<g class="in" style="animation-delay:{0.2+i*0.1:.2f}s">'
                    f'<rect x="{x}" y="{y}" width="{cw-12}" height="48" rx="6" fill="{CARD}" stroke="{LINE}"/>'
                    f'<rect class="gl" style="animation-delay:{i*0.5:.1f}s" x="{x}" y="{y+44}" width="{cw-12}" height="4" fill="{CU[2]}"/>'
                    f'<g class="tw" style="animation-delay:{i*0.4:.1f}s">{icon(t, x+12, y+12)}</g>'
                    f'<text x="{x+56}" y="{y+29}" font-size="14">{t}</text></g>')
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
