"""Build the tmqahihi profile using Python's standard library."""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import profile_art as art

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
SNAPSHOT = ASSETS / 'profile-snapshot.json'
USER = 'tmqahihi'
URL = 'https://github.com/' + USER
SNAKE_OUTPUT = f'https://raw.githubusercontent.com/{USER}/{USER}/output'
SNAKE_LIGHT = SNAKE_OUTPUT + '/github-snake.svg'
SNAKE_DARK = SNAKE_OUTPUT + '/github-snake-dark.svg'
ROWS = [
    ('APPLICATION SECURITY', ['API security', 'Web testing', 'OWASP'], art.ROSE),
    ('DEFENSIVE OPERATIONS', ['Threat hunting', 'SIEM & logs', 'Linux'], art.CYAN),
    ('WEB & AUTOMATION', ['Python / Flask', 'Node.js', 'Electron'], art.MINT),
]
DESCRIPTIONS = {
    'dochotmail': ('Read Outlook mail with Microsoft Graph.', 'Electron · Node.js'),
    'animal-ai': ('An AI web application built with Flask.', 'Python · Flask'),
    'thweb': ('PHP forms, routing and web exercises.', 'PHP · Web'),
    'th-lap-trinh-web': ('Server-side web programming labs.', 'PHP · HTML'),
    'bai02-website': ('Responsive layouts built for the web.', 'HTML · CSS'),
    'ThiCK': ('Final web development project.', 'Web engineering'),
}
# Snapshot from the public profile, including only nonzero calendar cells.
SEED = {
    'username': USER, 'date': '2026-12-04', 'repos': 10, 'followers': 0,
    'contributions': 53, 'languages': {'HTML': 3, 'PHP': 2, 'JavaScript': 1, 'Python': 1},
    'calendar': {'end': '2026-12-04', 'levels': {
        '2025-12-18': 2, '2026-03-29': 2, '2026-04-09': 1, '2026-04-13': 1, '2026-05-12': 1,
        '2026-11-02': 4, '2026-11-03': 1, '2026-11-04': 1, '2026-11-05': 1,
        '2026-11-06': 1, '2026-11-07': 1, '2026-11-08': 1, '2026-11-09': 4,
        '2026-11-15': 1, '2026-12-04': 1}},
}
LEVELS = dict(zip(('NONE','FIRST_QUARTILE','SECOND_QUARTILE','THIRD_QUARTILE','FOURTH_QUARTILE'),range(5)))
QUERY = """query($user:String!){user(login:$user){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionLevel}}}}}}"""


def get(url, data=None):
    headers = {'Accept':'application/vnd.github+json','User-Agent':'tmqahihi-profile'}
    token = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if data is not None:
        headers['Content-Type'] = 'application/json'
    request = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=headers)
    with urllib.request.urlopen(request, timeout=12) as response:
        return json.load(response)


def refresh(snapshot):
    today = datetime.now(timezone.utc).date().isoformat()
    try:
        # Apply the snapshot atomically so all numeric labels share the same date.
        user = get('https://api.github.com/users/' + USER)
        languages = Counter()
        for page in range(1, (user['public_repos'] // 100) + 2):
            repos = get(f'https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}')
            languages.update(r['language'] for r in repos if r.get('language'))
            if len(repos) < 100:
                break
        response = get('https://api.github.com/graphql', {'query':QUERY,'variables':{'user':USER}})
        graph = response['data']['user']['contributionsCollection']['contributionCalendar']
        days = [d for w in graph['weeks'] for d in w['contributionDays'] if d['date'] <= today]
        if not days:
            raise ValueError('empty calendar')
        by_count = sorted(languages.items(), key=lambda v:(-v[1], v[0]))
        top = dict(by_count[:5])
        if len(by_count) > 5:
            top['Other'] = sum(n for _, n in by_count[5:])
        return dict(username=USER,date=today,repos=user['public_repos'],followers=user['followers'],
                    contributions=graph['totalContributions'],languages=top,
                    calendar=dict(end=max(d['date'] for d in days),
                                  levels={d['date']:LEVELS[d['contributionLevel']] for d in days if d['contributionLevel']!='NONE'}))
    except (OSError, KeyError, IndexError, TypeError, ValueError) as exc:
        print(f'GitHub data unavailable ({type(exc).__name__}). Keeping the snapshot from {snapshot["date"]}.')
        return snapshot


def settings():
    path = ROOT/'profile.config.json'
    cfg = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    names = [r['name'] for r in cfg.get('featured_repos', []) if r.get('name') in DESCRIPTIONS]
    items = [dict(name=n,short=DESCRIPTIONS[n][0],stack=DESCRIPTIONS[n][1]) for n in dict.fromkeys(names or DESCRIPTIONS)]
    return dict(username=USER,display_name=cfg.get('display_name') or 'TÔN MINH QUÂN',rows=ROWS), items


def picture(key, alt):
    return (f'<picture>\n  <source media="(max-width: 650px)" srcset="assets/{key}-mobile.svg">\n'
            f'  <img src="assets/{key}.svg" width="100%" alt="{escape(alt, quote=True)}">\n</picture>')


def readme(cfg, items):
    badges = '\n'.join(f'  <a href="{URL}/{r["name"]}"><img src="assets/badge-{i+1:02d}.svg" height="30" alt="Open {r["name"]}"></a>'
                       for i,r in enumerate(items))
    blocks = [picture('header',cfg['display_name']+' (@tmqahihi) · Application security, defensive operations and web automation.'),
              picture('telemetry','Public repository count, yearly contributions, featured projects, followers and primary languages.'),
              picture('featured','Selected projects: '+', '.join(r['name'] for r in items)+'. Project links follow.'),
              '<p align="center">\n'+badges+'\n</p>',
              '### Contribution snake\n\n'
              '<picture>\n'
              '  <source media="(prefers-reduced-motion: reduce) and (max-width: 650px)" srcset="assets/snake-mobile.svg">\n'
              '  <source media="(prefers-reduced-motion: reduce)" srcset="assets/snake.svg">\n'
              f'  <source media="(prefers-color-scheme: dark)" srcset="{SNAKE_DARK}">\n'
              f'  <img src="{SNAKE_LIGHT}" width="100%" alt="A snake eats the squares on tmqahihi’s GitHub contribution calendar.">\n'
              '</picture>',
              f'<p align="center"><a href="{URL}?tab=repositories">All repositories</a></p>']
    return '\n\n'.join(blocks)+'\n'


def save(path, content):
    path.write_text(content, encoding='utf-8', newline='\n')


def validate():
    ns = '{http://www.w3.org/2000/svg}'
    doc = (ROOT/'README.md').read_text(encoding='utf-8')
    for ref in re.findall(r'(?:src|srcset)="([^"]+)"', doc):
        if ref in (SNAKE_LIGHT, SNAKE_DARK):
            continue
        if not (ROOT/ref).is_file():
            raise ValueError('Broken profile image: '+ref)
    for path in ASSETS.glob('*.svg'):
        svg = ET.parse(path).getroot()
        if svg.tag != ns+'svg' or not svg.get('viewBox') or svg.get('role')!='img' or not svg.findtext(ns+'title'):
            raise ValueError('Invalid SVG image or missing accessibility metadata: '+path.name)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--offline',action='store_true', help='Use the last complete public snapshot')
    ap.add_argument('--validate-only',action='store_true')
    args=ap.parse_args()
    if args.validate_only:
        validate()
        return
    cfg,items=settings()
    ASSETS.mkdir(exist_ok=True)
    snap=json.loads(SNAPSHOT.read_text(encoding='utf-8')) if SNAPSHOT.exists() else SEED
    if not args.offline:
        snap=refresh(snap)
    save(SNAPSHOT,json.dumps(snap,ensure_ascii=False,indent=2)+'\n')
    for mobile,suffix in [(False,''),(True,'-mobile')]:
        for name,image in [('header',art.hero(cfg,mobile)),('telemetry',art.telemetry(snap,len(items),mobile)),
                           ('featured',art.featured(items,mobile)),('snake',art.calendar(snap,mobile))]:
            save(ASSETS/(name+suffix+'.svg'),image)
    for i,r in enumerate(items):
        save(ASSETS/f'badge-{i+1:02d}.svg',art.badge(r,i))
    save(ROOT/'README.md',readme(cfg,items))
    validate()
    print('Profile rebuilt and local SVG references verified.')


if __name__=='__main__':
    main()
