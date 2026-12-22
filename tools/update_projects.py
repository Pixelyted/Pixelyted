#!/usr/bin/env python3
"""Refreshes the project sections of README.md from GitHub.

"Currently working on" = the public repo you pushed to most recently.
"Other projects"       = your other public repos, newest first.
Runs daily from .github/workflows/update-profile.yml.
"""
import html, json, os, re, urllib.error, urllib.request
from pathlib import Path

USER = "Pixelyted"
HIDE = {"Pixelyted", "personal-project"}      # repos that should never be listed
MAX_OTHERS = 8
# Used only while a repo has no description on GitHub.
FALLBACK = {
    "every-tracker-u-need-well-i-think":
        "A schedule maker for Fedora with a pixel-dungeon look. It also tracks deadlines, habits and a budget, and can sync with Google Calendar.",
    "d20-and-d6-dnd-stat-and-stuff":
        "A small dice roller for D&D. It rolls a d20, a d6 or a full set of character stats.",
}
README = Path(__file__).resolve().parent.parent / "README.md"

def api(path, missing=None):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404 and missing is not None:
            return missing
        raise                                  # fail loudly, keep the old README

def about(repo):
    return html.escape(repo["description"] or FALLBACK.get(repo["name"], ""))

def link(repo):
    return f'<a href="{repo["html_url"]}"><b>{html.escape(repo["name"])}</b></a>'

def current(repo):
    out = [f'➤ {link(repo)}' + (f' · <code>{repo["language"]}</code>' if repo["language"] else "")]
    if about(repo):
        out += ["", about(repo)]
    # up to two pictures from docs/screenshots
    files = api(f'/repos/{USER}/{repo["name"]}/contents/docs/screenshots', missing=[])
    pics = [f for f in files if f["name"].lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))]
    pics = sorted(pics, key=lambda f: f["name"], reverse=True)[:2]
    if pics:
        width = "49%" if len(pics) == 2 else "80%"
        out += ["", '<p align="center">']
        out += [f'  <a href="{repo["html_url"]}"><img src="{f["download_url"]}" width="{width}" '
                f'alt="Screenshot of {html.escape(repo["name"])}: {html.escape(Path(f["name"]).stem)}"></a>' for f in pics]
        out += ["</p>"]
    return "\n".join(out)

def others(repos):
    if not repos:
        return "Nothing else here yet."
    return "\n".join(f'- {link(r)}' + (f' · <code>{r["language"]}</code>' if r["language"] else "")
                     + (f"<br>{about(r)}" if about(r) else "") for r in repos[:MAX_OTHERS])

def fill(text, name, body):
    new, n = re.subn(f"(<!-- {name}:start -->\n).*?(<!-- {name}:end -->)",
                     lambda m: m[1] + body + "\n" + m[2], text, flags=re.S)
    if n != 1:
        raise SystemExit(f"README.md needs exactly one '{name}' marker pair")
    return new

def main():
    repos = [r for r in api(f"/users/{USER}/repos?per_page=100&sort=pushed&direction=desc")
             if not (r["fork"] or r["archived"] or r["private"] or r["name"] in HIDE)]
    if not repos:
        raise SystemExit("No public repos found; README left alone")
    text = README.read_text()
    text = fill(text, "current", current(repos[0]))
    text = fill(text, "projects", others(repos[1:]))
    README.write_text(text)
    print("current:", repos[0]["name"], "| others:", ", ".join(r["name"] for r in repos[1:]) or "none")

if __name__ == "__main__":
    main()
