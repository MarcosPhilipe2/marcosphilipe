"""Generate a local SVG from public, owned, non-fork repositories."""
import json
import os
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

COLORS = {"Python": "#3572A5", "JavaScript": "#f1e05a", "HTML": "#e34c26",
          "CSS": "#563d7c", "Shell": "#89e051", "TypeScript": "#3178c6",
          "Dockerfile": "#384d54"}


def api(path, token):
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "profile-language-stats"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request("https://api.github.com" + path, headers=headers), timeout=30) as response:
        return json.load(response)


def collect(owner, get):
    totals = Counter()
    page = 1
    while True:
        repos = get(f"/users/{quote(owner, safe='')}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(repos, list):
            raise ValueError("Unexpected repository response")
        for repo in repos:
            if repo["fork"] or repo["private"] or repo["name"].casefold() == owner.casefold():
                continue
            if repo["owner"]["login"].casefold() != owner.casefold():
                continue
            name = quote(repo["name"], safe="")
            languages = get(f"/repos/{quote(owner, safe='')}/{name}/languages")
            if not isinstance(languages, dict) or any(type(v) is not int or v < 0 for v in languages.values()):
                raise ValueError("Unexpected language response")
            totals.update(languages)
        if len(repos) < 100:
            break
        page += 1
    return totals


def render(totals):
    ranked = sorted(((k, v) for k, v in totals.items() if v > 0), key=lambda x: (-x[1], x[0]))
    total = sum(v for _, v in ranked)
    if not total:
        raise ValueError("No language data; preserving previous card")
    visible = ranked[:6]
    if len(ranked) > 6:
        visible.append(("Other", sum(v for _, v in ranked[6:])))
    height = 91 + 25 * len(visible)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="495" height="{height}" viewBox="0 0 495 {height}" role="img" aria-labelledby="title">',
             '<title id="title">Linguagens nos repositórios públicos</title>',
             f'<rect x="0.5" y="0.5" width="494" height="{height-1}" rx="6" fill="#1a1b26" stroke="#a9b1d6"/>',
             '<g font-family="Verdana, sans-serif" font-size="13" fill="#a9b1d6">',
             '<text x="24" y="29" font-size="17" font-weight="bold" fill="#7aa2f7">Most Used Languages</text>',
             '<defs><clipPath id="bar"><rect x="24" y="42" width="447" height="10" rx="5"/></clipPath></defs>',
             '<g clip-path="url(#bar)">']
    x = 24
    for name, value in visible:
        width = 447 * value / total
        parts.append(f'<rect x="{x:.5f}" y="42" width="{width:.5f}" height="10" fill="{COLORS.get(name, "#8792a2")}"/>')
        x += width
    parts.append("</g>")
    for i, (name, value) in enumerate(visible):
        y = 77 + i * 25
        parts.append(f'<circle cx="30" cy="{y-4}" r="5" fill="{COLORS.get(name, "#8792a2")}"/>')
        parts.append(f'<text x="44" y="{y}">{escape(name)}</text>')
        parts.append(f'<text x="471" y="{y}" text-anchor="end">{100*value/total:.1f}%</text>')
    parts.append(f'<text x="24" y="{height-12}" font-size="10">Public repositories · bytes of code</text></g></svg>')
    return "\n".join(parts) + "\n"


def main():
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "MarcosPhilipe2")
    token = os.environ.get("GITHUB_TOKEN", "")
    svg = render(collect(owner, lambda path: api(path, token)))
    destination = Path("assets/languages.svg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(svg, encoding="utf-8")
    temporary.replace(destination)


if __name__ == "__main__":
    main()
