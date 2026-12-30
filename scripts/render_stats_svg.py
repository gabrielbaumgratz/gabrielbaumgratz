#!/usr/bin/env python3
"""
Renders stats.svg / stats.en.svg from data/contributions.json and the GitHub API,
so the profile does not depend on third-party stats services.
"""
import json
import os
from collections import Counter
from datetime import date

import requests

ROOT = os.path.join(os.path.dirname(__file__), "..")
USERNAME = os.environ.get("GH_PROFILE_USER", "gabrielbaumgratz")
INK, PAPER, SOFT = "#183020", "#dcd4c0", "#3d5243"

TEXTS = {
    "stats.svg": ("Contribuições no último ano", "Sequência atual", "Maior sequência no ano",
                  "dias", "Linguagens nos repositórios públicos"),
    "stats.en.svg": ("Contributions in the last year", "Current streak", "Longest streak this year",
                     "days", "Languages in public repositories"),
}


def streaks(days, today):
    past = [d for d in days if d["date"] <= today]
    longest = run = 0
    for d in past:
        run = run + 1 if d["count"] else 0
        longest = max(longest, run)
    # An empty "today" does not break the streak yet.
    if past and past[-1]["date"] == today and not past[-1]["count"]:
        past.pop()
    current = 0
    for d in reversed(past):
        if not d["count"]:
            break
        current += 1
    return current, longest


def languages():
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    def get(url):
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        return resp.json()

    total = Counter()
    for repo in get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100"):
        if not repo["fork"]:
            total.update(get(repo["languages_url"]))
    size = sum(total.values()) or 1
    return [(name, value * 100 / size) for name, value in total.most_common(6)]


def render(labels, total, current, longest, langs):
    *titles, unit, lang_title = labels
    values = [f"{total}", f"{current} {unit}", f"{longest} {unit}"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 250" width="860" height="250" '
        'font-family="\'Segoe UI\', Helvetica, Arial, sans-serif">',
        f'<rect width="860" height="250" rx="8" fill="{PAPER}"/>',
    ]
    for i, (title, value) in enumerate(zip(titles, values)):
        x = 32 + i * 276
        parts.append(f'<text x="{x}" y="60" font-size="40" font-weight="700" fill="{INK}">{value}</text>')
        parts.append(f'<text x="{x}" y="84" font-size="14" fill="{SOFT}">{title}</text>')
    parts.append(f'<text x="32" y="130" font-size="14" font-weight="600" fill="{INK}">{lang_title}</text>')
    x = 32.0
    shown = sum(p for _, p in langs) or 1
    for i, (name, pct) in enumerate(langs):
        opacity = 1 - i * 0.16
        width = 796 * pct / shown
        parts.append(f'<rect x="{x:.1f}" y="146" width="{max(width - 2, 1):.1f}" height="16" '
                     f'fill="{INK}" opacity="{opacity:.2f}"/>')
        x += width
        lx, ly = 32 + (i % 3) * 276, 196 + (i // 3) * 28
        parts.append(f'<rect x="{lx}" y="{ly - 11}" width="12" height="12" fill="{INK}" opacity="{opacity:.2f}"/>')
        parts.append(f'<text x="{lx + 20}" y="{ly}" font-size="14" fill="{INK}">{name} {pct:.1f}%</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_mobile(labels, total, current, longest, langs):
    """Compact layout for phones: numbers in a row, languages in two columns."""
    *titles, unit, lang_title = labels
    values = [f"{total}", f"{current} {unit}", f"{longest} {unit}"]
    short = ("contribuições", "sequência atual", "maior sequência") if unit == "dias" else (
        "contributions", "current streak", "longest streak")
    height = 146 + 24 * ((len(langs) + 1) // 2)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 {height}" width="400" height="{height}" '
        'font-family="\'Segoe UI\', Helvetica, Arial, sans-serif">',
        f'<rect width="400" height="{height}" rx="8" fill="{PAPER}"/>',
    ]
    for i, (title, value) in enumerate(zip(titles, values)):
        x = 20 + i * 128
        parts.append(f'<text x="{x}" y="44" font-size="28" font-weight="700" fill="{INK}">{value}</text>')
        parts.append(f'<text x="{x}" y="64" font-size="12" fill="{SOFT}">{short[i]}</text>')
    parts.append(f'<text x="20" y="96" font-size="13" font-weight="600" fill="{INK}">{lang_title}</text>')
    x = 20.0
    shown = sum(p for _, p in langs) or 1
    for i, (name, pct) in enumerate(langs):
        opacity = 1 - i * 0.16
        width = 360 * pct / shown
        parts.append(f'<rect x="{x:.1f}" y="108" width="{max(width - 2, 1):.1f}" height="12" '
                     f'fill="{INK}" opacity="{opacity:.2f}"/>')
        x += width
        lx, ly = 20 + (i % 2) * 190, 144 + (i // 2) * 24
        parts.append(f'<rect x="{lx}" y="{ly - 11}" width="12" height="12" fill="{INK}" opacity="{opacity:.2f}"/>')
        parts.append(f'<text x="{lx + 20}" y="{ly}" font-size="14" fill="{INK}">{name} {pct:.1f}%</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    with open(os.path.join(ROOT, "data", "contributions.json"), encoding="utf-8") as f:
        data = json.load(f)
    current, longest = streaks(data["days"], date.today().isoformat())
    langs = languages()
    for name, labels in TEXTS.items():
        with open(os.path.join(ROOT, name.replace(".svg", "-mobile.svg")), "w", encoding="utf-8", newline="\n") as f:
            f.write(render_mobile(labels, data["total"], current, longest, langs))
        with open(os.path.join(ROOT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(render(labels, data["total"], current, longest, langs))


if __name__ == "__main__":
    assert streaks([{"date": "1", "count": 1}, {"date": "2", "count": 1}, {"date": "3", "count": 0}], "3") == (2, 2)
    main()
