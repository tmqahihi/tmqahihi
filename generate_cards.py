"""Render the GitHub profile from profile.config.json with the Python standard library."""
from __future__ import annotations
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any
import urllib.error
import urllib.parse
import urllib.request
from profile_art import hero, mail_card, animal_card, project_card, activity, pending_snake

ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / 'assets'
CONFIG_PATH = ROOT / 'profile.config.json'
def github_get_json(url: str, token: str | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "tmqahihi-cyberdeck-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def github_graphql(query: str, variables: dict[str, Any], token: str) -> Any:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "tmqahihi-cyberdeck-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


API_ERRORS = (urllib.error.URLError, OSError, ValueError)


def fetch_live_github_data(
    username: str, token: str | None
) -> dict[str, Any]:
    api = "https://api.github.com"
    account = urllib.parse.quote(username, safe="")
    user = github_get_json(f"{api}/users/{account}", token)
    repos = {}
    page = 1
    while True:
        batch = github_get_json(
            f"{api}/users/{account}/repos?per_page=100&type=owner&sort=full_name&page={page}", token)
        if not isinstance(batch, list):
            raise ValueError("Expected a GitHub repository list")
        for repo in batch:
            repos[repo["name"].lower()] = repo
        if len(batch) < 100:
            break
        page += 1

    stats = {"public_repos": int(user["public_repos"]), "total_stars": sum(r["stargazers_count"] for r in repos.values()), "contributions_year": None}

    if token:
        query = """query($login: String!) {
          user(login: $login) {
            contributionsCollection { contributionCalendar { totalContributions } }
          }
        }"""
        try:
            result = github_graphql(query, {"login": username}, token)
            node = (result.get("data") or {}).get("user") or {}
            collection = node.get("contributionsCollection") or {}
            value = (collection.get("contributionCalendar") or {}).get("totalContributions")
            if isinstance(value, int) and not result.get("errors"):
                stats["contributions_year"] = value
            else:
                print("[warn] Contribution total unavailable in GitHub GraphQL response")
        except API_ERRORS as exc:
            print(f"[warn] Contribution total unavailable: {exc}")

    return stats


def contact_url(value: str, *, allow_email: bool = False) -> str:
    """Accept configured public HTTPS links and a plain reporting email address."""
    value = value.strip()
    if not value or any(ch.isspace() or ord(ch) < 32 for ch in value):
        return ""
    try:
        parts = urllib.parse.urlsplit(value)
    except ValueError:
        return ""
    if parts.scheme == "https" and parts.hostname and not parts.username and not parts.password:
        return value
    if allow_email and parts.scheme == "mailto" and not parts.query and not parts.fragment:
        if re.fullmatch(r"[^@/\s]+@[^@/\s]+\.[^@/\s]+", parts.path) and parts.path.rsplit("@", 1)[1].lower() not in {"example.com", "example.org", "example.net"}:
            return value
    return ""


def contacts_for_display(config: dict[str, Any]):
    for key in ("github", "portfolio", "email", "telegram", "facebook"):
        item = config.get("contacts", {}).get(key, {})
        if item.get("enabled", True) and contact_url(item.get("url", ""), allow_email=key == "email"):
            yield key, item



def store(path: Path, value: str):
    # Do not replace timestamps or truncate an existing file during an interrupted write.
    if path.exists() and path.read_text(encoding="utf-8")==value:
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as tmp:
        tmp.write(value)
    Path(tmp.name).replace(path)


def repo_url(config, item):
    enc = lambda s: urllib.parse.quote(s, safe="")
    return f'https://github.com/{enc(config["username"])}/{enc(item["name"])}'


def readme(config):
    h=html.escape
    repos=config["featured_repos"]
    main=repos[:2]
    parts=[
        '<picture>',
        '  <source media="(max-width: 560px)" srcset="assets/header-mobile.svg">',
        f'  <img src="assets/header.svg" width="100%" alt="{h(config["display_name"])} · Hệ thống và bảo mật · Việt Nam">',
        '</picture>', '', config["intro"], '',
        '## Dự án chọn lọc','', '<p align="center">']
    for i,item in enumerate(main):
        asset=["featured.svg","animal-ai.svg"][i]
        desc=item["description_vi"]
        parts.append(f'  <a href="{h(repo_url(config,item))}"><img src="assets/{asset}" width="400" alt="{h(item["name"])} · {h(desc)}"></a>')
    parts.extend(['</p>', ''])
    if repos[2:]:
        links=[f'[{item["name"]}]({repo_url(config,item)})' for item in repos[2:]]
        parts.extend(['**Các dự án web khác**  ·  '+'  ·  '.join(links), ''])
    parts.append('## Công việc mình quan tâm')
    for skill in config['skills']:
        parts.extend(['',f'**{skill["heading_vi"]}**  ',skill["summary_vi"]])
    parts.extend(['', '<details>', '<summary>Thống kê &amp; lịch đóng góp GitHub</summary>', '',
                  '<img src="assets/telemetry.svg" width="100%" alt="Thống kê công khai của GitHub">',
                  '<img src="assets/snake.svg" width="100%" alt="Lịch đóng góp của tmqahihi">','', '</details>', ''])
    more=[f'<a href="{h(c["url"])}">{h(c["label"])}</a>' for k,c in contacts_for_display(config) if k!='github']
    url=f'https://github.com/{urllib.parse.quote(config["username"],safe="")}?tab=repositories'
    parts+=['---','', '  ·  '.join([f'[Xem tất cả repository ↗]({url})']+more),'']
    return '\n'.join(parts)


def sync_security(config):
    """Use an explicitly configured disclosure channel. Preserve manually maintained policy."""
    path = ROOT / '.well-known' / 'security.txt'
    contact = contact_url(config.get('security', {}).get('contact', ''), allow_email=True)
    if not contact:
        return
    if path.exists() and not path.read_text(encoding='utf-8').startswith('# Generated from profile.config.json'):
        return
    expiry = dt.datetime.now(dt.timezone.utc).date().replace(day=1) + dt.timedelta(days=180)
    store(path, f'# Generated from profile.config.json\nContact: {contact}\nExpires: {expiry}T23:59:59Z\nPreferred-Languages: vi, en\n')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--offline',action='store_true',help='Render locally and preserve the last GitHub snapshot')
    cli.add_argument('--sync-all',action='store_true',help='Refresh profile art and README')
    cli.add_argument('--sync-readme',action='store_true',help='Refresh the README alongside the profile art')
    cli.add_argument('--init-snake',action='store_true',help='Create the initial contribution panel if absent')
    cli.add_argument('--sync-security',action='store_true',help='Update generated disclosure policy if configured')
    cli.add_argument('--sync-stats',action='store_true',help='Only refresh the GitHub metrics panel')
    args=cli.parse_args()
    c=json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
    stats=None
    if not args.offline:
        try:
            stats=fetch_live_github_data(c['username'], os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN'))
        except API_ERRORS as exc:
            cli.exit(1, f'GitHub sync unavailable. Existing files preserved. {exc}\n')
    snapshot=ASSETS_DIR/'telemetry.svg'
    if stats is not None or not snapshot.exists():
        store(snapshot,activity(stats,dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')))
    if args.sync_stats:
        return
    outputs={'header.svg':hero(c),'header-mobile.svg':hero(c,True)}
    for i,item in enumerate(c['featured_repos'][:2]):
        drawing={'dochotmail':mail_card,'animal-ai':animal_card}.get(item['name'])
        outputs[['featured.svg','animal-ai.svg'][i]]=drawing(item['name']) if drawing else project_card(item)
    for filename,art in outputs.items():
        store(ASSETS_DIR/filename,art)
    if not (ASSETS_DIR/'snake.svg').exists():
        store(ASSETS_DIR/'snake.svg',pending_snake())
    if args.sync_all or args.sync_security:
        sync_security(c)
    if args.sync_all or args.sync_readme:
        store(ROOT/'README.md',readme(c))


if __name__=='__main__':
    main()
