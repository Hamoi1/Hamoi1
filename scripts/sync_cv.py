"""Sync the CV section of README.md from muhammad-dev.com/llms.txt.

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

CV_URL = "https://muhammad-dev.com/llms.txt"
README = os.path.join(os.path.dirname(__file__), "..", "README.md")
START, END = "<!-- CV:START -->", "<!-- CV:END -->"


def fetch(url, data=None, method="GET", headers=None):
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": "profile-sync", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(text):
    """Split llms.txt into {section title: [lines]}."""
    sections, current = {}, None
    for line in html.unescape(text).splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current and line.strip():
            sections[current].append(line.strip())
    return sections


def render(s):
    out = []
    if s.get("About"):
        out += ["### 👨‍💻 About Me", "", " ".join(s["About"]), ""]

    exp = s.get("Experience", [])
    if exp:
        out += ["### 💼 Experience", "", "| Role | Company | Period |", "| --- | --- | --- |"]
        for line in exp:
            m = re.match(r"- (.+?), (.+) \((.+)\)$", line)
            out.append(f"| **{m[1]}** | {m[2]} | {m[3]} |" if m else f"| {line[2:]} | | |")
        out.append("")

    projects = s.get("Projects", [])
    if projects:
        out += ["### 🚀 Featured Projects", "", "| Project | Description | Live |", "| --- | --- | --- |"]
        for line in projects:
            m = re.match(r"- \[(.+?)\]\((.+?)\): (.+)$", line)
            if not m:
                out.append(f"| {line[2:]} | | |")
                continue
            desc, live = m[3], ""
            lm = re.search(r"\s*Live at (\S+?)\.?$", desc)
            if lm:
                desc, live = desc[: lm.start()], f"[🔗 Visit]({lm[1]})"
            out.append(f"| [**{m[1]}**]({m[2]}) | {desc} | {live} |")
        out.append("")

    pkgs = s.get("Open-source packages", [])
    if pkgs:
        out += ["### 📦 Open-Source Packages", "", "| Package | Description | Downloads |", "| --- | --- | --- |"]
        for line in pkgs:
            m = re.match(r"- (\S+): (.+?)\s*Install: `composer require (\S+)`\.\s*Source: (\S+)$", line)
            if not m:
                out.append(f"| {line[2:]} | | |")
                continue
            badge = f"![downloads](https://img.shields.io/packagist/dt/{m[3]}?style=flat-square&color=238636&label=)"
            out.append(f"| [**{m[1]}**]({m[4]}) | {m[2]}<br>`composer require {m[3]}` | {badge} |")
        out.append("")

    return "\n".join(out).strip()


def replace_block(readme, block):
    if START not in readme or END not in readme:
        sys.exit("README is missing the CV markers")
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{START}\n{block}\n{END}{tail}"


def commit(content):
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    api = f"https://api.github.com/repos/{repo}/contents/README.md"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    sha = json.loads(fetch(api, headers=headers))["sha"]
    body = json.dumps({
        "message": "chore: sync readme with cv",
        "content": base64.b64encode(content.encode()).decode(),
        "sha": sha,
    }).encode()
    fetch(api, data=body, method="PUT", headers=headers)


def selftest():
    sample = "## Experience\n- Dev, Acme (01/2021 to Present)\n## Projects\n- [X](https://x.dev): Does it. Live at https://x.com.\n"
    out = render(parse(sample))
    assert "| **Dev** | Acme | 01/2021 to Present |" in out, out
    assert "[**X**](https://x.dev) | Does it. | [🔗 Visit](https://x.com)" in out, out
    assert replace_block(f"a{START}old{END}b", "new") == f"a{START}\nnew\n{END}b"
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    sections = parse(fetch(CV_URL))
    # Refuse to write when the CV looks broken, so the README is never wiped.
    if not sections.get("Projects") or not sections.get("Experience"):
        sys.exit("CV content looks incomplete, skipping update")
    with open(README, encoding="utf-8") as f:
        old = f.read()
    new = replace_block(old, render(sections))
    if new == old:
        print("README already matches the CV")
        return
    if "--commit" in sys.argv:
        commit(new)
        print("README committed")
    else:
        with open(README, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print("README updated locally")


if __name__ == "__main__":
    main()
