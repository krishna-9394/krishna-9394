"""Fill the README quest log with the latest public commits (short SHA, repo, message)."""

import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "krishna-9394")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
LIMIT = 8
README = "README.md"
START, END = "<!--START_SECTION:commits-->", "<!--END_SECTION:commits-->"


def fetch_commits():
    query = urllib.parse.urlencode(
        {"q": f"author:{USER}", "sort": "author-date", "order": "desc", "per_page": LIMIT}
    )
    req = urllib.request.Request(
        f"https://api.github.com/search/commits?{query}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {TOKEN}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp).get("items", [])


def icon(message):
    m = message.lower()
    if m.startswith(("fix", "bug", "hotfix")):
        return "🐛"
    if m.startswith(("feat", "add")):
        return "⚔️"
    if m.startswith(("test",)):
        return "🧪"
    if m.startswith(("refactor", "chore", "clean")):
        return "🛠️"
    if m.startswith(("doc", "readme")):
        return "📜"
    return "🗡️"


def ago(iso):
    then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    secs = int((datetime.now(timezone.utc) - then).total_seconds())
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if secs >= size:
            return f"{secs // size}{unit} ago"
    return "just now"


def build_table(items):
    rows = ["| | Commit ID | Repo | Quest | When |", "|---|---|---|---|---|"]
    if not items:
        rows.append("| 💤 | | | No public commits found yet | |")
    for c in items:
        msg = c["commit"]["message"].splitlines()[0].replace("|", "\\|")
        msg = msg if len(msg) <= 60 else msg[:57] + "..."
        repo = c["repository"]["full_name"]
        sha = c["sha"]
        when = ago(c["commit"]["author"]["date"])
        rows.append(
            f"| {icon(msg)} | [`{sha[:7]}`]({c['html_url']}) | "
            f"[{repo}](https://github.com/{repo}) | {msg} | {when} |"
        )
    return "\n".join(rows)


def main():
    table = build_table(fetch_commits())
    with open(README, encoding="utf-8") as f:
        content = f.read()
    pattern = re.compile(f"{re.escape(START)}.*?{re.escape(END)}", re.DOTALL)
    new = pattern.sub(f"{START}\n{table}\n{END}", content)
    if new != content:
        with open(README, "w", encoding="utf-8") as f:
            f.write(new)


if __name__ == "__main__":
    main()
