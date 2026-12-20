"""Builds the profile README + animated SVGs from your live GitHub data. stdlib only."""
import json, os, html, hashlib, glob, colorsys, textwrap, urllib.request
from datetime import datetime, timezone
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
U = cfg["username"]
FONT = "font-family=\"'Segoe UI',Helvetica,Arial,sans-serif\""
MONO = "font-family=\"'SFMono-Regular',Consolas,'Courier New',monospace\""
esc = lambda s: html.escape(str(s))

def api(path):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-builder"}
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.github.com" + path, headers=h), timeout=30))

def write(name, s):
    open(os.path.join(A, name), "w", encoding="utf-8").write(s)

def color(seed, shift=0, l=0.30, s=0.55):
    hue = (int(hashlib.md5(seed.encode()).hexdigest()[:4], 16) % 360 + shift) % 360
    r, g, b = colorsys.hls_to_rgb(hue / 360, l, s)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))

def ago(iso):
    d = (datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    return "today" if d < 1 else f"{d}d ago" if d < 30 else f"{d // 30}mo ago" if d < 365 else f"{d // 365}y ago"

def blobs(seed, w, h, uid):
    c1, c2 = color(seed), color(seed, 70)
    return (f'<g filter="url(#bl)"><circle cx="{w*0.2}" cy="{h*0.8}" r="{h*0.6}" fill="{c1}" opacity="0.6">'
            f'<animateTransform attributeName="transform" type="translate" values="0,0;60,-30;0,0" dur="14s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{w*0.85}" cy="{h*0.15}" r="{h*0.55}" fill="{c2}" opacity="0.55">'
            f'<animateTransform attributeName="transform" type="translate" values="0,0;-60,30;0,0" dur="18s" repeatCount="indefinite"/></circle></g>')

def frame(w, h, inner, r=22, extra_blobs=None, seed="x", glass=False):
    bg = extra_blobs if extra_blobs is not None else blobs(seed, w, h, "a")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>'
            f'<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="50"/></filter>'
            f'<clipPath id="c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="#0b0b0e"/>{bg}'
            f'<rect width="{w}" height="{h}" fill="#000" opacity="0.28"/>{inner}</g>'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="{r}" fill="none" stroke="#fff" stroke-opacity="0.1"/></svg>')

def pill_w(t, fs=13, pad=16): return int(len(t) * fs * 0.62 + pad * 2)
def pill(x, y, t, fs=13, pad=16, h=32):
    w = pill_w(t, fs, pad)
    return w, (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="#fff" fill-opacity="0.05" stroke="#fff" stroke-opacity="0.16"/>'
               f'<text x="{x+w/2}" y="{y+h/2+4.5}" text-anchor="middle" {MONO} font-size="{fs}" fill="#d6d6dc">{esc(t)}</text>')

def pill_rows(items, cx, y, maxw, fs=13, gap=12):
    rows, cur, cw = [], [], 0
    for t in items:
        w = pill_w(t, fs)
        if cur and cw + gap + w > maxw: rows.append(cur); cur, cw = [], 0
        cur.append(t); cw += w + (gap if len(cur) > 1 else 0)
    if cur: rows.append(cur)
    out = ""
    for row in rows:
        tot = sum(pill_w(t, fs) for t in row) + gap * (len(row) - 1); x = cx - tot / 2
        for t in row:
            w, s = pill(int(x), y, t, fs); out += s; x += w + gap
        y += 46
    return out, len(rows)

# ---------------- fetch ----------------
user = api(f"/users/{U}")
repos = api(f"/users/{U}/repos?per_page=100&sort=pushed&type=owner")
mine = [r for r in repos if not r["fork"] and not r["archived"] and r["name"].lower() != U.lower()
        and "hide" not in r.get("topics", []) and r["name"] not in cfg["exclude_repos"]]
show = [r for r in mine if "showcase" in r.get("topics", [])]
rest = sorted([r for r in mine if r not in show], key=lambda r: (r["stargazers_count"], r["pushed_at"]), reverse=True)
projects = (show + rest)[: cfg["max_projects"]]

# ---------------- banner ----------------
b = (f'<text x="500" y="195" text-anchor="middle" {FONT} font-size="76" font-weight="700" fill="#fff" letter-spacing="3">{esc(cfg["name"])}</text>'
     f'<text x="500" y="250" text-anchor="middle" {MONO} font-size="15" fill="#9a9aa6" letter-spacing="9">{esc(cfg["tagline"])}</text>')
ws = [pill_w(t) for t in cfg["roles"]]; x = 500 - (sum(ws) + 14 * (len(ws) - 1)) / 2
for t, w in zip(cfg["roles"], ws):
    b += pill(int(x), 290, t)[1]; x += w + 14
bb = ('<g filter="url(#bl)"><circle cx="250" cy="120" r="170" fill="#0f6b5c" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;120,60;0,0" dur="14s" repeatCount="indefinite"/></circle>'
      '<circle cx="780" cy="330" r="190" fill="#7a1f2b" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;-110,-50;0,0" dur="17s" repeatCount="indefinite"/></circle>'
      '<circle cx="520" cy="60" r="140" fill="#2b2f8f" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;60,90;0,0" dur="20s" repeatCount="indefinite"/></circle></g>')
write("banner.svg", frame(1000, 420, b, 26, bb))

# ---------------- about ----------------
h1, h2 = cfg["headline"]
ab = (f'<text x="40" y="140" {FONT} font-size="44" font-weight="700" fill="#fff">{esc(h1)}</text>'
      f'<text x="40" y="192" {FONT} font-size="44" font-weight="700" fill="#fff">{esc(h2)}</text>'
      f'<text x="40" y="250" {MONO} font-size="13" fill="#b9b9c4">{esc(cfg["subline"])}</text>')
abb = ('<g filter="url(#bl)"><circle cx="120" cy="260" r="150" fill="#8a2a1c" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;50,-30;0,0" dur="15s" repeatCount="indefinite"/></circle>'
       '<circle cx="520" cy="40" r="130" fill="#3a1d6e" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;-60,40;0,0" dur="18s" repeatCount="indefinite"/></circle></g>')
write("about.svg", frame(620, 300, ab, 22, abb))

# ---------------- side (3 mini cards, last one is LIVE) ----------------
latest = max(mine, key=lambda r: r["pushed_at"]) if mine else None
live = (latest["name"], f"pushed {ago(latest['pushed_at'])}") if latest else ("your next repo", "waiting for a first push")
def mini(y, label, title, sub):
    return (f'<rect x="0" y="{y}" width="360" height="92" rx="18" fill="#fff" fill-opacity="0.04" stroke="#fff" stroke-opacity="0.12"/>'
            f'<circle cx="28" cy="{y+27}" r="4.5" fill="#fff"><animate attributeName="opacity" values="1;0.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
            f'<text x="44" y="{y+31}" {MONO} font-size="11" fill="#a8a8b4" letter-spacing="4">{label}</text>'
            f'<text x="20" y="{y+60}" {FONT} font-size="20" font-weight="700" fill="#fff">{esc(title[:30])}</text>'
            f'<text x="20" y="{y+80}" {FONT} font-size="13" fill="#a8a8b4">{esc(sub[:44])}</text>')
sd = (mini(0, "NOW", cfg["now"]["title"], cfg["now"]["sub"]) + mini(104, "LEARNING", cfg["learning"]["title"], cfg["learning"]["sub"])
      + mini(208, "LATEST SHIP", live[0], live[1]))
sdb = ('<g filter="url(#bl)"><circle cx="60" cy="60" r="100" fill="#0f5f6b" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;30,-20;0,0" dur="13s" repeatCount="indefinite"/></circle>'
       '<circle cx="300" cy="250" r="110" fill="#7a1f4b" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;-30,20;0,0" dur="16s" repeatCount="indefinite"/></circle></g>')
write("side.svg", frame(360, 300, sd, 20, sdb))

# ---------------- stack (languages + topics, auto) ----------------
skip = {"showcase", "hide"}
langs = Counter(r["language"] for r in mine if r.get("language"))
topics = Counter(t for r in mine for t in r.get("topics", []) if t not in skip)
stack, seen = [], set()
for t in cfg["stack_always"] + [l for l, _ in langs.most_common(6)] + [t for t, _ in topics.most_common(14)]:
    if t.lower() not in seen: seen.add(t.lower()); stack.append(t)
stack = stack[:20]
body = f'<text x="500" y="52" text-anchor="middle" {MONO} font-size="12" fill="#8c8c98" letter-spacing="10">S T A C K</text>'
pr, n = pill_rows(stack, 500, 80, 880)
H = 80 + n * 46 + 24
sb = ('<g filter="url(#bl)"><circle cx="150" cy="100" r="150" fill="#1b4d3e" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;80,20;0,0" dur="16s" repeatCount="indefinite"/></circle>'
      f'<circle cx="850" cy="{H-40}" r="160" fill="#4a1d5e" opacity="0.55"><animateTransform attributeName="transform" type="translate" values="0,0;-80,-10;0,0" dur="19s" repeatCount="indefinite"/></circle></g>')
write("stack.svg", frame(1000, H, body + pr, 22, sb))

# ---------------- section header ----------------
def header(name, label):
    write(name, f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="70" viewBox="0 0 1000 70"><text x="500" y="44" text-anchor="middle" {MONO} font-size="12" fill="#8c8c98" letter-spacing="10">{esc(label)}</text></svg>')
header("h-projects.svg", "P R O J E C T S")

# ---------------- project cards (one clickable svg per repo) ----------------
for f in glob.glob(os.path.join(A, "card-*.svg")): os.remove(f)
cards = []
for i, r in enumerate(projects, 1):
    desc = r.get("description") or "No description yet — add one on the repo and it will show up here."
    lines = textwrap.wrap(desc, 50)
    if len(lines) > 2: lines = lines[:2]; lines[1] = lines[1].rstrip(".,; ")[:47] + "…"
    c = (f'<text x="28" y="48" {FONT} font-size="22" font-weight="700" fill="#fff">{esc(r["name"][:30])}</text>'
         f'<text x="432" y="46" text-anchor="end" {MONO} font-size="12" fill="#b0b0bc">★ {r["stargazers_count"]}</text>')
    for j, ln in enumerate(lines):
        c += f'<text x="28" y="{78 + j*21}" {FONT} font-size="14" fill="#b0b0bc">{esc(ln)}</text>'
    tags = ([r["language"]] if r.get("language") else []) + [t for t in r.get("topics", []) if t not in skip][:2]
    x = 28
    for t in tags:
        w, s = pill(x, 108, t, fs=11, pad=12, h=28); c += s; x += w + 8
    c += f'<text x="432" y="127" text-anchor="end" {MONO} font-size="11" fill="#8c8c98">updated {ago(r["pushed_at"])}</text>'
    write(f"card-{i}.svg", frame(460, 150, c, 18, blobs(r["name"], 460, 150, i)))
    cards.append((r["html_url"], f"card-{i}.svg", r["name"]))
if not cards:
    write("card-1.svg", frame(460, 150, f'<text x="28" y="80" {FONT} font-size="20" font-weight="700" fill="#fff">Your next project lands here</text><text x="28" y="108" {FONT} font-size="14" fill="#b0b0bc">Push a public repo and this fills in automatically.</text>', 18, blobs("empty", 460, 150, 1)))
    cards.append((user["html_url"], "card-1.svg", "next project"))

# ---------------- stats (self-rendered, no 3rd-party service) ----------------
stars = sum(r["stargazers_count"] for r in mine)
nums = [(user["public_repos"], "REPOS"), (stars, "STARS"), (user["followers"], "FOLLOWERS"), (len(langs), "LANGUAGES")]
st = ""
for k, (v, lab) in enumerate(nums):
    cx = 125 + k * 250
    st += (f'<text x="{cx}" y="62" text-anchor="middle" {FONT} font-size="38" font-weight="700" fill="#fff">{v}</text>'
           f'<text x="{cx}" y="86" text-anchor="middle" {MONO} font-size="11" fill="#8c8c98" letter-spacing="5">{lab}</text>')
tot = sum(langs.values()) or 1; x = 50; legend = ""; seg = ""
top = langs.most_common(6)
for k, (l, n) in enumerate(top):
    w = 900 * n / tot; col = color(l, 0, 0.55, 0.6)
    seg += f'<rect x="{x:.1f}" y="112" width="{w+1:.1f}" height="8" fill="{col}"/>'; x += w
lx = 50
for l, n in top:
    col = color(l, 0, 0.55, 0.6)
    legend += (f'<circle cx="{lx+4}" cy="146" r="4" fill="{col}"/><text x="{lx+14}" y="150" {MONO} font-size="11" fill="#a8a8b4">{esc(l)} {round(100*n/tot)}%</text>')
    lx += 30 + len(l) * 7 + 40
st += f'<clipPath id="bar"><rect x="50" y="112" width="900" height="8" rx="4"/></clipPath><g clip-path="url(#bar)">{seg}</g>{legend}'
sb2 = ('<g filter="url(#bl)"><circle cx="200" cy="90" r="120" fill="#12425a" opacity="0.5"/><circle cx="800" cy="100" r="130" fill="#5a1a33" opacity="0.5"/></g>')
write("stats.svg", frame(1000, 175, st, 22, sb2))

# ---------------- buttons ----------------
accent = {"GitHub": "#ffffff", "LinkedIn": "#5aa9ff", "Email": "#ff6b6b"}
for name in cfg["links"]:
    write(f"btn-{name.lower()}.svg",
          f'<svg xmlns="http://www.w3.org/2000/svg" width="160" height="44" viewBox="0 0 160 44"><rect x="1" y="1" width="158" height="42" rx="21" fill="#0b0b0e" stroke="{accent.get(name, "#aaa")}" stroke-opacity="0.75" stroke-width="1.5"><animate attributeName="stroke-opacity" values="0.75;0.25;0.75" dur="3s" repeatCount="indefinite"/></rect>'
          f'<text x="80" y="28.5" text-anchor="middle" {FONT} font-size="15" font-weight="600" fill="#fff">{esc(name)}</text></svg>')

# ---------------- README (cache-busted by content hash) ----------------
def src(n):
    return f"assets/{n}?v=" + hashlib.md5(open(os.path.join(A, n), "rb").read()).hexdigest()[:8]
R = '<div align="center">\n\n'
R += f'<img src="{src("banner.svg")}" alt="{esc(cfg["name"])}" width="100%"/>\n\n'
R += f'<p><img src="{src("about.svg")}" alt="about" width="58%"/> <img src="{src("side.svg")}" alt="now" width="35%"/></p>\n\n'
R += f'<img src="{src("stats.svg")}" alt="stats" width="100%"/>\n\n'
R += f'<img src="{src("stack.svg")}" alt="stack" width="100%"/>\n\n'
R += f'<img src="{src("h-projects.svg")}" alt="projects" width="100%"/>\n\n'
for k in range(0, len(cards), 2):
    R += "<p>\n" + "\n".join(f'<a href="{u}"><img src="{src(f)}" alt="{esc(n)}" width="49%"/></a>' for u, f, n in cards[k:k+2]) + "\n</p>\n\n"
R += "<br/>\n\n" + "\n".join(f'<a href="{u}"><img src="{src("btn-" + n.lower() + ".svg")}" alt="{n}" height="44"/></a>' for n, u in cfg["links"].items())
R += "\n\n</div>\n"
open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(R)
print(f"OK: {len(projects)} projects, {len(stack)} stack tags")
