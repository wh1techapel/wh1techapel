"""Build local SVG cards using only public, owned, non-fork GitHub repositories.

Requires Python 3.12+ and GitHub CLI (both available on GitHub-hosted runners).
GH_TOKEN is supplied by Actions. For local use, authenticate with `gh auth login`.
"""

import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
BLUE, SKY, IVORY, GRAY, INK = "#1D71B8", "#36A9D1", "#FCFCEE", "#E3E3D3", "#313234"
SANS = "Arial, Helvetica, sans-serif"
MONO = "Consolas, Liberation Mono, monospace"


def api(endpoint, paginate=False):
    """Read GitHub through gh; never print credentials or API response bodies."""
    args = ["gh", "api", "--hostname", "github.com", endpoint]
    if paginate:
        args += ["--paginate", "--slurp"]
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def collect_snapshot(username):
    """The public /users endpoint and an explicit filter exclude private data."""
    pages = api(f"users/{quote(username)}/repos?type=owner&per_page=100", paginate=True)
    repos = [repo for page in pages for repo in page
             if repo.get("private") is False and repo.get("fork") is False
             and repo.get("visibility") == "public"
             and repo.get("owner", {}).get("login", "").lower() == username.lower()]
    languages = Counter()
    for repo in repos:
        endpoint = f"repos/{quote(username)}/{quote(repo['name'])}/languages"
        languages.update(api(endpoint))
    pushed = [repo["pushed_at"] for repo in repos if repo.get("pushed_at")]
    return {
        "repository_count": len(repos),
        "stars": sum(repo["stargazers_count"] for repo in repos),
        "last_push": max(pushed)[:10] if pushed else "No public pushes yet",
        "languages": dict(languages),
        "updated": datetime.now(timezone.utc).date().isoformat(),
    }


def text(x, y, value, size=16, color=INK, weight=400, mono=False, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{MONO if mono else SANS}" '
            f'font-size="{size}" font-weight="{weight}" fill="{color}" {extra}>'
            f'{escape(str(value))}</text>')


def frame(title, description, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="288" viewBox="0 0 440 288" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title>
<desc id="desc">{escape(description)}</desc>
<rect x=".5" y=".5" width="439" height="287" rx="4" fill="{IVORY}" stroke="{GRAY}"/>
<rect x="1" y="1" width="438" height="4" fill="{BLUE}"/>
{body}
</svg>
'''


def render_cards(snapshot):
    """Render facts without rankings, inferred expertise, or private metadata."""
    stamp = f"AS OF {snapshot['updated']} UTC"
    body = text(24, 35, "PUBLIC WORK / 01", 12, BLUE, 700, True)
    body += text(24, 70, "A small activity snapshot", 23, INK, 700)
    body += text(24, 134, snapshot["repository_count"], 46, BLUE, 700)
    body += text(230, 134, snapshot["stars"], 46, BLUE, 700)
    body += text(24, 161, "Owned repositories", 16)
    body += text(230, 161, "Stars received", 16)
    body += f'<path d="M24 185H416" stroke="{GRAY}"/>'
    body += text(24, 214, "Latest public push", 16)
    body += text(416, 214, snapshot["last_push"], 15, BLUE, mono=True, extra='text-anchor="end"')
    body += text(24, 250, "Public, non-fork repositories only.", 14)
    body += text(24, 273, stamp, 12, BLUE, mono=True)
    description = (f"As of {snapshot['updated']} UTC: {snapshot['repository_count']} public, owned, "
                   f"non-fork repositories, {snapshot['stars']} stars received. "
                   f"Latest public push: {snapshot['last_push']}. Source: GitHub REST API.")
    stats = frame("Public work snapshot", description, body)

    languages = sorted(snapshot["languages"].items(), key=lambda item: (-item[1], item[0]))
    total = sum(value for _, value in languages)
    rows = languages[:6]
    if len(languages) > 6:
        rows.append(("Other", sum(value for _, value in languages[6:])))
    body = text(24, 35, "CODE COMPOSITION / 02", 12, BLUE, 700, True)
    body += text(24, 70, "Languages in public code", 23, INK, 700)
    descriptions = []
    for index, (name, value) in enumerate(rows):
        share = value / total * 100
        y = 99 + index * 21
        body += f'<rect x="24" y="{y-10}" width="4" height="12" fill="{BLUE if index % 2 == 0 else SKY}"/>'
        body += text(38, y, name, 16)
        percentage = "<0.1%" if 0 < share < 0.1 else f"{share:.1f}%"
        body += text(416, y, percentage, 15, BLUE, mono=True, extra='text-anchor="end"')
        descriptions.append(f"{name}: {percentage}")
    if not total:
        body += text(24, 114, "No public language data yet.", 16)
    body += f'<path d="M24 235H416" stroke="{GRAY}"/>'
    body += text(24, 255, "Share of bytes, not proficiency.", 14)
    body += text(24, 277, stamp, 12, BLUE, mono=True)
    description = (f"As of {snapshot['updated']} UTC. Public, owned, non-fork repository bytes. "
                   + "; ".join(descriptions) + ". Code composition is not a skill assessment.")
    return {"stats.svg": stats, "top-langs.svg": frame("Languages in public code", description, body)}


def main():
    username = os.environ.get("PROFILE_USER", "wh1techapel")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", username):
        raise SystemExit("PROFILE_USER must be a valid GitHub username.")
    # Fetch everything before touching existing cards. API failures leave them intact.
    cards = render_cards(collect_snapshot(username))
    output = ROOT / "profile"
    output.mkdir(exist_ok=True)
    for filename, content in cards.items():
        temporary = output / f".{filename}.tmp"
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(output / filename)
    print("Updated two cards from public, owned, non-fork repositories.")


if __name__ == "__main__":
    main()
