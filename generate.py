"""Builds the pixel-square SVG cards for the profile README.
Runs daily in GitHub Actions; needs only Python + Pillow."""
import io, json, os, re, urllib.request
from datetime import date, timedelta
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
LINKS = [("Website", "https://jener.dev"), ("JenerOS", f"https://github.com/{USER}/JenerOS"),
         ("JenerScouts", f"https://github.com/{USER}/JenerScouts")]

W, BG, FG, DIM = 840, "#0d1117", "#e6edf3", "#7d8590"
REDS = ["#1b1f24", "#4a0d10", "#8b1a1f", "#c9252c", "#ff3b42"]
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
OUT = "cards"

def get(url, js=True):
    req = urllib.request.Request(url, headers={"User-Agent": "readme-cards"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    data = urllib.request.urlopen(req, timeout=30).read()
    return json.loads(data) if js else data

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def svg(h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'font-family="{FONT}"><title>{title}</title>'
            f'<style>.f{{opacity:0;animation:f .5s ease forwards}}@keyframes f{{to{{opacity:1}}}}'
            f'.p{{animation:p 2.4s ease-in-out infinite}}@keyframes p{{50%{{opacity:.45}}}}</style>'
            f'<rect width="{W}" height="{h}" rx="12" fill="{BG}" stroke="#30363d"/>{body}</svg>')

def label(x, y, name, cmd):
    return (f'<rect x="{x}" y="{y-10}" width="10" height="10" fill="{REDS[4]}"/>'
            f'<text x="{x+18}" y="{y}" fill="{FG}" font-size="15" font-weight="700">{name}</text>'
            f'<text x="{x+24+len(name)*9}" y="{y}" fill="{DIM}" font-size="13">{cmd}</text>')

# 5x7 pixel font (only letters you need; add more as you like)
GLYPHS = {
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}

def header():
    img = Image.open(io.BytesIO(get(f"https://github.com/{USER}.png?size=200", js=False))).convert("RGB")
    g, px = 40, 6
    img = img.resize((g, g), Image.LANCZOS)
    bg = img.getpixel((2, 2))
    body, ox, oy = [], 40, 30
    for y in range(g):
        for x in range(g):
            rgb = img.getpixel((x, y))
            if sum(abs(a - b) for a, b in zip(rgb, bg)) < 40: continue  # drop avatar background
            v = sum(rgb) // 3  # bright skin -> bright red, hair/shirt -> dark red
            c = REDS[1 + min(3, v * 4 // 256)]
            d = (x + y) * 0.012
            body.append(f'<rect class="f" style="animation-delay:{d:.2f}s" x="{ox+x*px}" y="{oy+y*px}" '
                        f'width="{px-1}" height="{px-1}" fill="{c}"/>')
    tx, s = 330, 14
    for i, ch in enumerate(NAME):
        for r, row in enumerate(GLYPHS.get(ch, GLYPHS["E"])):
            for c, bit in enumerate(row):
                if bit == "1":
                    body.append(f'<rect class="f" style="animation-delay:{0.6+i*0.12:.2f}s" '
                                f'x="{tx+i*6*s+c*s}" y="{60+r*s}" width="{s-2}" height="{s-2}" fill="{REDS[4]}"/>')
    body.append(f'<text x="{tx}" y="200" fill="{FG}" font-size="16" font-weight="700">{esc(TAGLINE)}</text>')
    body.append(f'<rect class="p" x="{tx}" y="220" width="8" height="8" fill="{REDS[4]}"/>'
                f'<text x="{tx+16}" y="229" fill="{DIM}" font-size="13">@{USER} · {SITE}</text>')
    return svg(300, "".join(body), f"{NAME} header")

def about():
    body, y = [label(30, 40, "about", "git log --graph")], 80
    for i, (msg, when) in enumerate(COMMITS):
        h = __import__("hashlib").sha1(msg.encode()).hexdigest()[:7]
        d = f'class="f" style="animation-delay:{i*0.15:.2f}s"'
        if i < len(COMMITS) - 1:
            body.append(f'<rect x="38" y="{y+4}" width="3" height="32" fill="{REDS[2]}"/>')
        head = f'<tspan fill="{REDS[4]}">(HEAD → main) </tspan>' if i == 0 else ""
        body.append(f'<g {d}><rect x="32" y="{y-8}" width="15" height="15" fill="{REDS[4]}"/>'
                    f'<text x="64" y="{y+4}" font-size="14" fill="{DIM}">{h} '
                    f'{head}<tspan fill="{FG}">{esc(msg)}</tspan></text>'
                    f'<text x="{W-30}" y="{y+4}" text-anchor="end" font-size="12" fill="{DIM}">{when}</text></g>')
        y += 36
    return svg(y + 10, "".join(body), "about")

def stack():
    body = [label(30, 40, "stack", f"ls ~/stack | wc -l   {len(STACK)}")]
    cw = (W - 60) // 4
    for i, t in enumerate(STACK):
        x, y = 30 + (i % 4) * cw, 65 + (i // 4) * 62
        body.append(f'<g class="f" style="animation-delay:{i*0.08:.2f}s">'
                    f'<rect x="{x}" y="{y}" width="{cw-12}" height="50" rx="4" fill="#161b22" stroke="{REDS[1]}"/>'
                    f'<rect x="{x+12}" y="{y+17}" width="16" height="16" fill="{REDS[3+i%2]}"/>'
                    f'<text x="{x+40}" y="{y+30}" fill="{FG}" font-size="14">{t}</text></g>')
    return svg(65 + ((len(STACK) + 3) // 4) * 62 + 10, "".join(body), "stack")

def contributions():
    html = get(f"https://github.com/users/{USER}/contributions", js=False).decode()
    tips = {m[0]: m[1] for m in re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)<', html)}
    days = []
    for d, i, lvl in re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)" data-level="(\d)"', html):
        m = re.match(r"(\d+) contribution", tips.get(i, ""))
        days.append((d, int(m.group(1)) if m else 0, int(lvl)))
    days.sort()
    return days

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
    # stats card
    nums = [("contribs", total), ("repos", u["public_repos"]), ("stars", sum(r["stargazers_count"] for r in repos)),
            ("followers", u["followers"]), ("streak", cur)]
    mx = max(v for _, v in nums) or 1
    body = [label(30, 40, "stats", "cat ~/.github")]
    for i, (k, v) in enumerate(nums):
        x, hgt = 40 + i * 80, max(1, round(v / mx * 8))
        for b in range(8):
            c = REDS[4 - (b * 3) // 8] if b < hgt else REDS[0]
            body.append(f'<rect class="f" style="animation-delay:{(i*8+b)*0.02:.2f}s" x="{x}" y="{170-b*13}" width="50" height="10" fill="{c}"/>')
        body.append(f'<text x="{x+25}" y="200" text-anchor="middle" fill="{FG}" font-size="14" font-weight="700">{v}</text>'
                    f'<text x="{x+25}" y="216" text-anchor="middle" fill="{DIM}" font-size="11">{k}</text>')
    body.append(label(470, 40, "languages", ""))
    tot = sum(langs.values()) or 1
    for i, (l, n) in enumerate(sorted(langs.items(), key=lambda t: -t[1])[:5]):
        y, cells = 70 + i * 28, max(1, round(n / tot * 20))
        for c in range(20):
            body.append(f'<rect x="{470+c*13}" y="{y}" width="10" height="14" fill="{REDS[4] if c < cells else REDS[0]}"/>')
        body.append(f'<text x="{745}" y="{y+12}" fill="{DIM}" font-size="12">{l}</text>')
    stats = svg(235, "".join(body), "stats")
    # streak heatmap
    body = [label(30, 40, "streak", f"{total} contributions this year")]
    if days:
        start = date.fromisoformat(days[0][0])
        for d, n, lvl in days:
            off = (date.fromisoformat(d) - start).days + start.isoweekday() % 7
            x, y = 30 + (off // 7) * 12, 62 + (off % 7) * 12
            body.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="1" fill="{REDS[lvl]}"><title>{d}: {n}</title></rect>')
    body.append(f'<text x="30" y="170" fill="{FG}" font-size="14" font-weight="700">{cur} days</text>'
                f'<text x="110" y="170" fill="{DIM}" font-size="12">current streak</text>'
                f'<text x="260" y="170" fill="{FG}" font-size="14" font-weight="700">{best} days</text>'
                f'<text x="340" y="170" fill="{DIM}" font-size="12">longest streak</text>'
                f'<text x="{W-30}" y="170" text-anchor="end" fill="{DIM}" font-size="11">updated {date.today()}</text>')
    return stats, svg(190, "".join(body), "streak")

def links():
    body = [label(30, 40, "links", "")]
    for i, (t, _) in enumerate(LINKS):
        body.append(f'<rect x="{30+i*190}" y="58" width="12" height="12" fill="{REDS[4]}"/>'
                    f'<text x="{50+i*190}" y="69" fill="{FG}" font-size="14">{t}</text>')
    return svg(90, "".join(body), "links")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    days = contributions()
    st, sk = stats_and_streak(days)
    for name, s in [("header", header()), ("about", about()), ("stack", stack()),
                    ("stats", st), ("streak", sk), ("links", links())]:
        open(f"{OUT}/{name}.svg", "w", encoding="utf-8").write(s)
    print("cards written")
