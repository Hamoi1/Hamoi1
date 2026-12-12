"""Render terminal.svg (the profile card) from muhammad-dev.com/llms.txt.

Usage: python scripts/sync_cv.py [--commit] [--selftest]
--commit pushes the change through the GitHub API so the commit is signed.
"""
import base64
import html
import json
import os
import re
import sys
import urllib.request
from xml.sax.saxutils import escape

CV_URL = "https://muhammad-dev.com/llms.txt"
USER = "Hamoi1"
OUT = "terminal.svg"
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", OUT)

# Not in the CV, so kept here; edit when your stack changes.
STACK = "Laravel, Livewire, Filament, Flutter"
LANGS = "PHP, Blade, TypeScript, JavaScript"

ART = ["    __  ___", "   /  |/  /", "  / /|_/ /", " / /  / /", "/_/  /_/",
       " ______", "|  ____|", "| |__", "|  __|", "| |____", "|______|"]


def fetch(url, data=None, method="GET", headers=None):
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": "profile-sync", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(text):
    """Split llms.txt into {section: [lines]}; the title and summary go under '#' and '>'."""
    sections, current = {"#": [], ">": []}, None
    for line in html.unescape(text).splitlines():
        line = line.strip()
        if line.startswith("## "):
            current = line[3:]
            sections[current] = []
        elif line.startswith("# "):
            sections["#"].append(line[2:])
        elif line.startswith("> ") and current is None:
            sections[">"].append(line[2:])
        elif current and line:
            sections[current].append(line)
    return sections


def build_rows(s, gh):
    about = " ".join(s.get("About", []))
    summary = " ".join(s[">"])
    rows = [("Name", s["#"][0] if s["#"] else USER)]
    m = re.match(r"(.+?) in (.+?)\.", summary)
    if m:
        rows += [("Role", m[1]), ("Location", m[2])]
    m = re.search(r"Since (\d{4})", about)
    if m:
        rows.append(("Since", m[1]))
    rows += [("Stack", STACK), ("Languages", LANGS)]
    m = re.search(r"an? (\w+) degree from (.+?) \((.+?)\)", about)
    if m:
        rows.append(("Degree", f"{m[1]}, {m[2]} ({m[3]})"))
    if gh:
        rows.append(("GitHub", f"{gh['public_repos']} repos · {gh['followers']} followers"))
    pkgs = s.get("Open-source packages", [])
    if pkgs:
        rows.append(("Packages", f"{len(pkgs)} on Packagist"))
    jobs = []
    for line in s.get("Experience", []):
        m = re.match(r"- (.+?), (.+) \((.+?) to (.+?)\)$", line)
        if m:
            jobs.append((f"{m[3]} - {m[4]}", m[1], m[2]))
    return rows, jobs


def render_svg(rows, jobs):
    t = lambda x: escape(str(x))  # SVG must be valid XML or browsers show nothing
    W, info_x, lh = 860, 150, 21
    y0 = 84
    out = []
    out.append(f'<text x="{info_x}" y="{y0}"><tspan class="g b">muhammad</tspan><tspan class="m">@</tspan><tspan class="g b">hamoi1</tspan></text>')
    out.append(f'<text x="{info_x}" y="{y0 + lh}" class="d">{"-" * 40}</text>')
    y = y0 + 2 * lh
    for k, v in rows:
        out.append(f'<text x="{info_x}" y="{y}"><tspan class="k">{t(k)}</tspan><tspan class="m">: </tspan>{t(v)}</text>')
        y += lh
    for i, c in enumerate(["#0d1117", "#ff7b72", "#3fb950", "#d29922", "#58a6ff", "#bc8cff", "#39c5cf", "#f0f6fc"]):
        out.append(f'<rect x="{info_x + i * 28}" y="{y - 6}" width="28" height="14" fill="{c}"/>')
    art = "".join(f'<text x="28" y="{80 + i * 14}" class="a">{t(l)}</text>' for i, l in enumerate(ART))
    y = max(y + 44, 80 + len(ART) * 14 + 30)
    out.append(f'<text x="28" y="{y}"><tspan class="g">~ $</tspan> cat experience.log</text>')
    for when, role, org in jobs:
        y += 24
        out.append(f'<text x="28" y="{y}"><tspan class="m">[{t(when)}]</tspan></text>'
                   f'<text x="210" y="{y}"><tspan class="w b">{t(role)}</tspan> <tspan class="m">@</tspan> {t(org)}</text>')
    y += 30
    out.append(f'<text x="28" y="{y}" class="g">~ $</text><rect class="cur" x="62" y="{y - 13}" width="8" height="16" fill="#3fb950"/>')
    H = y + 28
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Muhammad Esmail profile card">
<style>
text{{font:13px 'JetBrains Mono',SFMono-Regular,Consolas,Menlo,monospace;fill:#c9d1d9;white-space:pre}}
.a{{font-size:11px;fill:#3fb950}} .g{{fill:#3fb950}} .k{{fill:#58a6ff;font-weight:600}} .m{{fill:#8b949e}}
.d{{fill:#30363d}} .w{{fill:#f0f6fc}} .b{{font-weight:700}} .t{{font-size:12px;fill:#8b949e}}
.cur{{animation:blink 1s steps(1) infinite}} @keyframes blink{{50%{{opacity:0}}}}
</style>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="#010409" stroke="#30363d"/>
<path d="M0.5 12.5a12 12 0 0 1 12-12h{W - 25}a12 12 0 0 1 12 12v27.5h-{W - 1}z" fill="#161b22"/>
<line x1="0.5" y1="40.5" x2="{W - 0.5}" y2="40.5" stroke="#30363d"/>
<circle cx="22" cy="20" r="6" fill="#ff5f57"/><circle cx="42" cy="20" r="6" fill="#febc2e"/><circle cx="62" cy="20" r="6" fill="#28c840"/>
<text x="{W // 2}" y="24" text-anchor="middle" class="t">muhammad@hamoi1: ~</text>
{art}
{"".join(out)}
</svg>
"""


def commit(path, content):
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    api = f"https://api.github.com/repos/{repo}/contents/{path}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    body = {"message": "chore: sync profile card with cv", "content": base64.b64encode(content.encode()).decode()}
    try:
        body["sha"] = json.loads(fetch(api, headers=headers))["sha"]
    except urllib.error.HTTPError as e:
        if e.code != 404:  # 404 just means the file is new
            raise
    fetch(api, data=json.dumps(body).encode(), method="PUT", headers=headers)


def selftest():
    s = parse("# Jo & Co\n\n> Dev in Town, Land.\n\n## About\nSince 2021 I code. I hold an IT degree from Uni (2022–2026).\n"
              "## Experience\n- Dev, Acme (01/2021 to Present)\n")
    rows, jobs = build_rows(s, {"public_repos": 5, "followers": 2})
    assert ("Role", "Dev") in rows and ("Location", "Town, Land") in rows, rows
    assert ("Degree", "IT, Uni (2022–2026)") in rows, rows
    assert jobs == [("01/2021 - Present", "Dev", "Acme")], jobs
    svg = render_svg(rows, jobs)
    assert "Jo &amp; Co" in svg and "Jo & Co" not in svg
    import xml.dom.minidom
    xml.dom.minidom.parseString(svg)
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    s = parse(fetch(CV_URL))
    # Refuse to write when the CV looks broken, so the card is never wiped.
    if not s["#"] or not s.get("Experience"):
        sys.exit("CV content looks incomplete, skipping update")
    try:
        gh = json.loads(fetch(f"https://api.github.com/users/{USER}"))
    except Exception:
        gh = None  # GitHub stats are optional
    svg = render_svg(*build_rows(s, gh))
    old = open(OUT_PATH, encoding="utf-8").read() if os.path.exists(OUT_PATH) else ""
    if svg == old:
        print("Card already matches the CV")
        return
    if "--commit" in sys.argv:
        commit(OUT, svg)
        print("Card committed")
    else:
        with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print("Card updated locally")


if __name__ == "__main__":
    main()
