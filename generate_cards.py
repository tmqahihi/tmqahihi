#!/usr/bin/env python3
"""
Sovereign Cyberdeck Profile Generator for tmqahihi (Tôn Minh Quân)
------------------------------------------------------------------
Reads `profile.config.json` and (unless --offline is set) fetches live
GitHub REST & GraphQL stats to generate:
  - assets/header.svg
  - assets/telemetry.svg
  - assets/featured.svg
  - assets/snake.svg (only when --init-snake or missing)
  - README.md (when --sync-all or --sync-readme)
  - .well-known/security.txt (when --sync-all or --sync-security)

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import random
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "profile.config.json"
ASSETS_DIR = ROOT / "assets"

LANG_COLORS: dict[str, str] = {
    "JavaScript": "#00f0ff",
    "TypeScript": "#38bdf8",
    "Python": "#10b981",
    "PHP": "#818cf8",
    "HTML": "#f43f5e",
    "CSS": "#38bdf8",
    "C++": "#f43f5e",
    "C": "#6366f1",
    "Rust": "#f59e0b",
    "Go": "#22d3ee",
    "Shell": "#10b981",
    "Java": "#f59e0b",
    "Vue": "#10b981",
    "SCSS": "#ec4899",
}

SKILL_PALETTES: dict[str, dict[str, str]] = {
    "rose": {
        "title": "#f43f5e",
        "dot": "#f43f5e",
        "fill": "#160a14",
        "stroke": "#521d30",
        "text": "#fda4af",
        "wire": "#f43f5e",
    },
    "cyan": {
        "title": "#38bdf8",
        "dot": "#00f0ff",
        "fill": "#071426",
        "stroke": "#14406b",
        "text": "#7dd3fc",
        "wire": "#00f0ff",
    },
    "emerald": {
        "title": "#10b981",
        "dot": "#10b981",
        "fill": "#061815",
        "stroke": "#134e42",
        "text": "#a7f3d0",
        "wire": "#10b981",
    },
}

DISPLAY_FONT = (
    "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', "
    "'Inter', Roboto, 'Noto Sans', Arial, sans-serif"
)
MONO_FONT = (
    "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, "
    "'SF Mono', Menlo, Consolas, monospace"
)


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return f"rgba(0, 240, 255, {alpha})"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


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


def fetch_live_github_data(
    username: str, config: dict[str, Any], token: str | None
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    fallback = config["fallback_stats"]
    stats: dict[str, Any] = {
        "public_repos": fallback["public_repos"],
        "contributions_year": fallback["contributions_year"],
        "total_stars": fallback["total_stars"],
        "followers": fallback["followers"],
        "total_forks": fallback["total_forks"],
        "languages": list(fallback["languages"]),
        "active_since": config.get("active_since", 2023),
    }
    featured = [dict(r) for r in config["featured_repos"]]

    try:
        user = github_get_json(f"https://api.github.com/users/{username}", token)
        stats["public_repos"] = int(user.get("public_repos", stats["public_repos"]))
        stats["followers"] = int(user.get("followers", stats["followers"]))
        created = user.get("created_at")
        if created and len(created) >= 4:
            stats["active_since"] = int(created[:4])

        repos = github_get_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&sort=updated",
            token,
        )
        if isinstance(repos, list) and repos:
            repo_map = {r["name"].lower(): r for r in repos if isinstance(r, dict)}
            stats["total_stars"] = sum(int(r.get("stargazers_count", 0)) for r in repos)
            stats["total_forks"] = sum(int(r.get("forks_count", 0)) for r in repos)

            # Update live stars/forks on featured repos
            for item in featured:
                live = repo_map.get(item["name"].lower())
                if live:
                    item["stars"] = int(live.get("stargazers_count", 0))
                    item["forks"] = int(live.get("forks_count", 0))
                    if live.get("language") and item["language"] == "Web Stack":
                        item["language"] = live["language"]

            # Aggregate language bytes across non-fork repos
            lang_bytes: dict[str, int] = {}
            for r in repos:
                if r.get("fork") or r.get("name", "").lower() == username.lower():
                    continue
                langs_url = r.get("languages_url")
                if not langs_url:
                    continue
                try:
                    repo_langs = github_get_json(langs_url, token)
                    if isinstance(repo_langs, dict):
                        for lang, count in repo_langs.items():
                            lang_bytes[lang] = lang_bytes.get(lang, 0) + int(count)
                except Exception:
                    primary = r.get("language")
                    if primary:
                        lang_bytes[primary] = lang_bytes.get(primary, 0) + 1000

            total_bytes = sum(lang_bytes.values())
            if total_bytes > 0:
                sorted_langs = sorted(
                    lang_bytes.items(), key=lambda kv: kv[1], reverse=True
                )[:5]
                top_total = sum(v for _, v in sorted_langs)
                langs_out = []
                running = 0
                for idx, (lang, val) in enumerate(sorted_langs):
                    if idx == len(sorted_langs) - 1:
                        pct = max(1, 100 - running)
                    else:
                        pct = max(1, round(val * 100 / top_total))
                        running += pct
                    langs_out.append(
                        {
                            "name": lang,
                            "percent": pct,
                            "color": LANG_COLORS.get(lang, "#94a3b8"),
                        }
                    )
                stats["languages"] = langs_out

        # Fetch yearly contribution total via GraphQL when token is present
        if token:
            gql = """
            query($login: String!) {
              user(login: $login) {
                contributionsCollection {
                  contributionCalendar {
                    totalContributions
                  }
                }
              }
            }
            """
            res = github_graphql(gql, {"login": username}, token)
            total_contrib = (
                res.get("data", {})
                .get("user", {})
                .get("contributionsCollection", {})
                .get("contributionCalendar", {})
                .get("totalContributions")
            )
            if isinstance(total_contrib, int):
                stats["contributions_year"] = total_contrib

    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        print(f"[warn] Live GitHub API fetch skipped ({exc}); using fallback_stats.")

    return stats, featured


def build_header_svg(config: dict[str, Any]) -> str:
    # Deterministic stardust coordinates so diffs stay clean
    rng = random.Random(20261204)
    star_layers = []
    for layer_idx, (count, r_min, r_max) in enumerate(
        [(16, 0.7, 1.2), (14, 0.8, 1.4), (12, 0.6, 1.1)], start=1
    ):
        dots = []
        for _ in range(count):
            sx = rng.randint(24, 976)
            sy = rng.randint(24, 656)
            sr = round(rng.uniform(r_min, r_max), 2)
            col = rng.choice(["#00f0ff", "#e2e8f0", "#38bdf8", "#10b981", "#f43f5e"])
            dots.append(f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{col}"/>')
        star_layers.append(
            f'    <g class="star-t{layer_idx}">' + "".join(dots) + "</g>"
        )
    stars_markup = "\n".join(star_layers)

    # Render the 3 numbered skill rows strictly left of x=556 (Data Bus sits at x=576)
    skill_y_starts = [264, 330, 396]
    bus_nodes = []
    skill_blocks = []

    for idx, skill in enumerate(config["skills"][:3]):
        base_y = skill_y_starts[idx]
        pal = SKILL_PALETTES.get(skill.get("accent", "cyan"), SKILL_PALETTES["cyan"])
        pill_y = base_y + 10
        pill_mid_y = pill_y + 12

        # Title line
        block = [
            f'  <!-- Skill Row {skill["index"]} -->',
            f'  <polygon points="48,{base_y - 7} 52,{base_y - 3} 48,{base_y + 1} 44,{base_y - 3}" fill="{pal["dot"]}" filter="url(#cyber-bloom)"/>',
            f'  <text x="60" y="{base_y}" font-family="{MONO_FONT}" font-size="11" font-weight="800" letter-spacing="1.6" fill="{pal["title"]}">{esc(skill["index"])} // {esc(skill["title"])}</text>',
        ]

        # Pill badges with dynamic width capped neatly left of Data Bus
        cur_x = 44
        for tag in skill["tags"][:5]:
            pw = max(68, int(len(tag) * 6.2 + 18))
            if cur_x + pw > 556:
                pw = max(56, 556 - cur_x)
            cx = cur_x + pw / 2
            block.append(
                f'  <rect x="{cur_x}" y="{pill_y}" width="{pw}" height="24" rx="5" fill="{pal["fill"]}" stroke="{pal["stroke"]}" stroke-width="1"/>'
            )
            block.append(
                f'  <text x="{cx:.1f}" y="{pill_y + 15.5}" text-anchor="middle" font-family="{MONO_FONT}" font-size="10" font-weight="600" fill="{pal["text"]}">{esc(tag)}</text>'
            )
            cur_x += pw + 7

        skill_blocks.append("\n".join(block))
        bus_nodes.append((pill_mid_y, pal["wire"], idx))

    skills_markup = "\n\n".join(skill_blocks)

    # Data Bus & Signal Traces feeding into Radar (center 784, 282, outer r=132 -> left edge x=652)
    trace_specs = [
        (bus_nodes[0][0], bus_nodes[0][1], "M 576,286 L 598,286 L 616,246 L 664,246", "2.8s"),
        (bus_nodes[1][0], bus_nodes[1][1], "M 576,352 L 620,352 L 644,316 L 672,316", "3.4s"),
        (bus_nodes[2][0], bus_nodes[2][1], "M 576,418 L 632,418 L 668,368 L 702,368", "4.0s"),
    ]
    traces_markup_lines = [
        '  <!-- Vertical Data Bus & Animated Signal Traces -->',
        '  <line x1="576" y1="256" x2="576" y2="438" stroke="#1e293b" stroke-width="1.2" stroke-dasharray="3 4"/>',
    ]
    for ny, col, path_d, dur in trace_specs:
        traces_markup_lines.extend(
            [
                f'  <path d="{path_d}" fill="none" stroke="{col}" stroke-opacity="0.22" stroke-width="1.3"/>',
                f'  <path d="{path_d}" fill="none" stroke="{col}" stroke-width="1.8" stroke-dasharray="18 110" stroke-linecap="round" filter="url(#cyber-bloom)">',
                f'    <animate attributeName="stroke-dashoffset" from="128" to="0" dur="{dur}" repeatCount="indefinite"/>',
                "  </path>",
                f'  <circle cx="576" cy="{ny}" r="4.2" fill="#040711" stroke="{col}" stroke-width="1.6"/>',
                f'  <circle cx="576" cy="{ny}" r="2" fill="{col}" filter="url(#cyber-bloom)"/>',
            ]
        )
    traces_markup = "\n".join(traces_markup_lines)

    # Bottom Floating Glass Dock (5 pills cleanly symmetric inside x=58..942, extra width for GitHub handle)
    contact_order = ["github", "portfolio", "email", "telegram", "facebook"]
    dock_dots = ["#00f0ff", "#10b981", "#38bdf8", "#818cf8", "#f43f5e"]
    dock_widths = [196, 160, 160, 160, 160]
    dock_pills = []
    gap = 12
    px = 58
    for i, key in enumerate(contact_order):
        c_info = config["contacts"].get(key, {})
        label = c_info.get("label", key.upper())
        dot_col = dock_dots[i]
        pill_w = dock_widths[i]
        dock_pills.extend(
            [
                f'  <rect x="{px}" y="566" width="{pill_w}" height="34" rx="17" fill="#081226" stroke="{hex_to_rgba(dot_col, 0.35)}" stroke-width="1"/>',
                f'  <circle cx="{px + 18}" cy="583" r="3.5" fill="{dot_col}" filter="url(#cyber-bloom)"/>',
                f'  <text x="{px + 29}" y="586.5" font-family="{MONO_FONT}" font-size="10.2" font-weight="700" letter-spacing="0.8" fill="#e2e8f0">{esc(label)}</text>',
            ]
        )
        px += pill_w + gap
    dock_markup = "\n".join(dock_pills)

    # Radar degree tick marks (every 15 degrees on r=132)
    tick_lines = []
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        r_in = 124 if deg % 90 == 0 else (127 if deg % 45 == 0 else 129)
        r_out = 132
        x1, y1 = round(math.cos(rad) * r_in, 1), round(math.sin(rad) * r_in, 1)
        x2, y2 = round(math.cos(rad) * r_out, 1), round(math.sin(rad) * r_out, 1)
        stroke = "#00f0ff" if deg % 90 == 0 else "#334155"
        sw = "1.4" if deg % 90 == 0 else "0.9"
        tick_lines.append(
            f'      <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
    ticks_markup = "\n".join(tick_lines)

    # Waveform sine paths (extended width=1824 so horizontal loop translate(-912,0) is seamless!)
    def make_sine(amp: float, periods: int, y_mid: float, phase: float = 0.0) -> str:
        pts = []
        total_w = 1824
        step = 12
        for x in range(0, total_w + step, step):
            angle = (x / 912.0) * 2 * math.pi * periods + phase
            y = y_mid + amp * math.sin(angle) * (0.72 + 0.28 * math.cos(angle * 0.5))
            pts.append(f"{'M' if x == 0 else 'L'} {x},{y:.1f}")
        return " ".join(pts)

    wave_cyan = make_sine(11.5, 4, 513.0, 0.0)
    wave_emerald = make_sine(8.0, 6, 515.0, 1.3)
    wave_rose = make_sine(6.0, 3, 514.0, 2.4)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 680" width="100%" role="img" aria-label="{esc(config["display_name"])} ({esc(config["username"])}) — Sovereign Cyberdeck Architecture">
  <defs>
    <!-- Card Obsidian Backdrop -->
    <linearGradient id="bg-obsidian" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#040711"/>
      <stop offset="45%" stop-color="#020409"/>
      <stop offset="82%" stop-color="#010206"/>
      <stop offset="100%" stop-color="#000103"/>
    </linearGradient>

    <!-- Luminous Outer Bezel -->
    <linearGradient id="bezel-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.95"/>
      <stop offset="28%" stop-color="#e2e8f0" stop-opacity="0.35"/>
      <stop offset="55%" stop-color="#6366f1" stop-opacity="0.75"/>
      <stop offset="80%" stop-color="#10b981" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#f43f5e" stop-opacity="0.85"/>
    </linearGradient>

    <!-- Dock Glass Border -->
    <linearGradient id="dock-border" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.65"/>
      <stop offset="50%" stop-color="#334155" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0.65"/>
    </linearGradient>

    <!-- Dock Surface -->
    <linearGradient id="dock-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#071022"/>
      <stop offset="100%" stop-color="#030712"/>
    </linearGradient>

    <!-- Liquid Titanium Hero Name -->
    <linearGradient id="liquid-titanium" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="30%" stop-color="#f8fafc"/>
      <stop offset="65%" stop-color="#cbd5e1"/>
      <stop offset="88%" stop-color="#94a3b8"/>
      <stop offset="100%" stop-color="#e2e8f0"/>
    </linearGradient>

    <!-- Animated Laser Flare Sweep on Hero Name -->
    <linearGradient id="laser-flare" x1="-40%" y1="0%" x2="140%" y2="0%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0"/>
      <stop offset="44%" stop-color="#00f0ff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="0.95"/>
      <stop offset="53%" stop-color="#00f0ff" stop-opacity="0.75"/>
      <stop offset="58%" stop-color="#00f0ff" stop-opacity="0"/>
      <stop offset="100%" stop-color="#00f0ff" stop-opacity="0"/>
      <animate attributeName="x1" values="-120%;120%" dur="4.8s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="0%;240%" dur="4.8s" repeatCount="indefinite"/>
    </linearGradient>

    <!-- Ambient Radial Glows -->
    <radialGradient id="glow-cyan" cx="15%" cy="14%" r="48%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.16"/>
      <stop offset="60%" stop-color="#00f0ff" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="#00f0ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glow-rose" cx="88%" cy="20%" r="44%">
      <stop offset="0%" stop-color="#f43f5e" stop-opacity="0.14"/>
      <stop offset="60%" stop-color="#f43f5e" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="#f43f5e" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glow-radar" cx="78%" cy="42%" r="28%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.18"/>
      <stop offset="48%" stop-color="#10b981" stop-opacity="0.07"/>
      <stop offset="100%" stop-color="#00f0ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glow-emerald" cx="50%" cy="96%" r="46%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.12"/>
      <stop offset="65%" stop-color="#10b981" stop-opacity="0.02"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>

    <!-- Radar Sweep Wedge Gradient -->
    <linearGradient id="sweep-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.34"/>
      <stop offset="55%" stop-color="#10b981" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#00f0ff" stop-opacity="0"/>
    </linearGradient>

    <!-- Tactical 40x40 Grid Pattern -->
    <pattern id="tactical-grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1e293b" stroke-width="0.6" stroke-opacity="0.32"/>
      <circle cx="0" cy="0" r="0.85" fill="#00f0ff" fill-opacity="0.38"/>
    </pattern>

    <!-- Cyber Bloom Glow Filter -->
    <filter id="cyber-bloom" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.1" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>

    <clipPath id="card-clip">
      <rect x="1" y="1" width="998" height="678" rx="20"/>
    </clipPath>
    <clipPath id="wave-clip">
      <rect x="46" y="492" width="908" height="42" rx="6"/>
    </clipPath>

    <style>
      .star-t1 {{ animation: twinkleA 3.6s ease-in-out infinite; }}
      .star-t2 {{ animation: twinkleB 5.1s ease-in-out infinite; }}
      .star-t3 {{ animation: twinkleC 6.8s ease-in-out infinite; }}
      @keyframes twinkleA {{ 0%, 100% {{ opacity: 0.2; }} 50% {{ opacity: 0.78; }} }}
      @keyframes twinkleB {{ 0%, 100% {{ opacity: 0.55; }} 50% {{ opacity: 0.14; }} }}
      @keyframes twinkleC {{ 0%, 100% {{ opacity: 0.18; }} 50% {{ opacity: 0.62; }} }}
      .spin-ccw-slow {{ animation: spinCCW 80s linear infinite; }}
      .spin-cw-med {{ animation: spinCW 42s linear infinite; }}
      .spin-ccw-inner {{ animation: spinCCW 26s linear infinite; }}
      .radar-sweep {{ animation: spinCW 6.4s linear infinite; }}
      @keyframes spinCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes spinCCW {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
      .wave-a {{ animation: slideWave 4.2s linear infinite; }}
      .wave-b {{ animation: slideWave 2.9s linear infinite; }}
      .wave-c {{ animation: slideWave 5.6s linear infinite; }}
      @keyframes slideWave {{ from {{ transform: translateX(0px); }} to {{ transform: translateX(-912px); }} }}
    </style>
  </defs>

  <!-- Clipped Background Layers -->
  <g clip-path="url(#card-clip)">
    <rect x="0" y="0" width="1000" height="680" fill="url(#bg-obsidian)"/>
    <rect x="0" y="0" width="1000" height="680" fill="url(#tactical-grid)"/>
    <rect x="0" y="0" width="1000" height="680" fill="url(#glow-cyan)"/>
    <rect x="0" y="0" width="1000" height="680" fill="url(#glow-rose)"/>
    <rect x="0" y="0" width="1000" height="680" fill="url(#glow-radar)"/>
    <rect x="0" y="0" width="1000" height="680" fill="url(#glow-emerald)"/>
{stars_markup}
  </g>

  <!-- Outer Bezel & Inset Hairline -->
  <rect x="1" y="1" width="998" height="678" rx="20" fill="none" stroke="url(#bezel-grad)" stroke-width="1.4"/>
  <rect x="8" y="8" width="984" height="664" rx="15" fill="none" stroke="#1e293b" stroke-opacity="0.52" stroke-width="0.9"/>

  <!-- 4 Cyan Corner Crosshairs -->
  <g stroke="#00f0ff" stroke-opacity="0.72" stroke-width="1.1">
    <path d="M 18,24 L 30,24 M 24,18 L 24,30"/>
    <path d="M 970,24 L 982,24 M 976,18 L 976,30"/>
    <path d="M 18,656 L 30,656 M 24,650 L 24,662"/>
    <path d="M 970,656 L 982,656 M 976,650 L 976,662"/>
  </g>

  <!-- Top Telemetry Bar -->
  <rect x="44" y="29" width="268" height="30" rx="15" fill="#061322" stroke="#113c63" stroke-width="1"/>
  <circle cx="63" cy="44" r="4" fill="#10b981" filter="url(#cyber-bloom)"/>
  <circle cx="63" cy="44" r="4" fill="none" stroke="#10b981" stroke-width="1.2">
    <animate attributeName="r" values="4;9.5;4" dur="1.9s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.85;0;0.85" dur="1.9s" repeatCount="indefinite"/>
  </circle>
  <text x="77" y="48" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.5" fill="#38bdf8">{esc(config["status_badge"])}</text>
  <text x="956" y="48" text-anchor="end" font-family="{MONO_FONT}" font-size="10.2" font-weight="600" letter-spacing="1.5" fill="#64748b">{esc(config["clearance_line"])}</text>
  <line x1="44" y1="78" x2="956" y2="78" stroke="#1e293b" stroke-width="1" stroke-dasharray="4 4"/>

  <!-- Hero Identity Left -->
  <!-- Geometric Cyber Crest -->
  <g transform="translate(57, 108)">
    <polygon points="0,-13 11.3,-6.5 11.3,6.5 0,13 -11.3,6.5 -11.3,-6.5" fill="#061626" stroke="#00f0ff" stroke-width="1.4" filter="url(#cyber-bloom)"/>
    <polygon points="0,-6 5.2,0 0,6 -5.2,0" fill="#00f0ff" fill-opacity="0.85"/>
    <circle cx="0" cy="0" r="1.8" fill="#040711"/>
  </g>
  <text x="78" y="112" font-family="{MONO_FONT}" font-size="12.5" font-weight="800" letter-spacing="2.2" fill="#00f0ff">{esc(config["handle_spaced"])}</text>
  <text x="234" y="112" font-family="{MONO_FONT}" font-size="10.8" font-weight="600" letter-spacing="1.6" fill="#94a3b8">//  {esc(config["handle_tag"])}</text>

  <!-- Hero Display Name + Laser Sweep -->
  <text x="44" y="164" font-family="{DISPLAY_FONT}" font-size="40" font-weight="900" letter-spacing="3.2" fill="url(#liquid-titanium)">{esc(config["display_name"])}</text>
  <text x="44" y="164" font-family="{DISPLAY_FONT}" font-size="40" font-weight="900" letter-spacing="3.2" fill="url(#laser-flare)">{esc(config["display_name"])}</text>

  <!-- Subtitle & Tagline (Strictly clear of right radar) -->
  <text x="44" y="194" font-family="{MONO_FONT}" font-size="10.8" font-weight="700" letter-spacing="1.6" fill="#cbd5e1">{esc(config["subtitle"])}</text>
  <text x="44" y="218" font-family="{DISPLAY_FONT}" font-size="11.8" font-style="italic" fill="#64748b">{esc(config["tagline"])}</text>

  <!-- 3 Numbered Skill Rows -->
{skills_markup}

  <!-- Data Bus & Animated Signal Traces -->
{traces_markup}

  <!-- Right Tactical Radar HUD -->
  <g transform="translate(784, 282)">
    <!-- Subtle Crosshair Axes -->
    <line x1="-142" y1="0" x2="142" y2="0" stroke="#1e293b" stroke-opacity="0.65" stroke-width="0.8" stroke-dasharray="3 4"/>
    <line x1="0" y1="-142" x2="0" y2="142" stroke="#1e293b" stroke-opacity="0.65" stroke-width="0.8" stroke-dasharray="3 4"/>

    <!-- Rotating Outer Calibration Ring -->
    <g class="spin-ccw-slow">
      <circle cx="0" cy="0" r="132" fill="none" stroke="#1e293b" stroke-width="1" stroke-dasharray="6 4"/>
{ticks_markup}
    </g>

    <!-- Rotating Mid Tactical Ring -->
    <g class="spin-cw-med">
      <circle cx="0" cy="0" r="102" fill="none" stroke="#00f0ff" stroke-opacity="0.24" stroke-width="1" stroke-dasharray="14 8 3 8"/>
      <circle cx="0" cy="0" r="82" fill="none" stroke="#334155" stroke-opacity="0.55" stroke-width="0.9" stroke-dasharray="2 5"/>
    </g>

    <!-- Animated Radar Sweep Wedge -->
    <g class="radar-sweep">
      <path d="M 0,0 L 0,-102 A 102,102 0 0,1 88.3,-51 Z" fill="url(#sweep-grad)"/>
      <line x1="0" y1="0" x2="0" y2="-102" stroke="#00f0ff" stroke-width="1.5" stroke-opacity="0.85" filter="url(#cyber-bloom)"/>
    </g>

    <!-- Glowing Inner Orbital Core Rings -->
    <circle cx="0" cy="0" r="62" fill="#04111f" fill-opacity="0.55" stroke="#00f0ff" stroke-width="1.6" filter="url(#cyber-bloom)"/>
    <g class="spin-ccw-inner">
      <circle cx="0" cy="0" r="44" fill="none" stroke="#10b981" stroke-opacity="0.68" stroke-width="1.1" stroke-dasharray="8 5"/>
    </g>
    <circle cx="0" cy="0" r="24" fill="none" stroke="#00f0ff" stroke-opacity="0.38" stroke-width="0.9"/>

    <!-- Inner Ring Micro Labels -->
    <text x="0" y="-49" text-anchor="middle" font-family="{MONO_FONT}" font-size="7.5" font-weight="700" fill="#7dd3fc">SEC-0</text>
    <text x="48" y="3" text-anchor="start" font-family="{MONO_FONT}" font-size="7.5" font-weight="700" fill="#7dd3fc">R1</text>
    <text x="0" y="56" text-anchor="middle" font-family="{MONO_FONT}" font-size="7.5" font-weight="700" fill="#7dd3fc">SYS-2</text>
    <text x="-48" y="3" text-anchor="end" font-family="{MONO_FONT}" font-size="7.5" font-weight="700" fill="#7dd3fc">R3</text>

    <!-- Core Center Node -->
    <circle cx="0" cy="0" r="5" fill="#00f0ff" filter="url(#cyber-bloom)"/>
    <circle cx="0" cy="0" r="5" fill="none" stroke="#00f0ff" stroke-width="1.2">
      <animate attributeName="r" values="5;16;5" dur="2.4s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.8;0;0.8" dur="2.4s" repeatCount="indefinite"/>
    </circle>

    <!-- Cardinal Telemetry Markers -->
    <text x="0" y="-140" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.5" font-weight="700" letter-spacing="1.2" fill="#00f0ff">000° SECTOR_ALPHA</text>
    <text x="0" y="148" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.5" font-weight="600" letter-spacing="1.2" fill="#64748b">180° NADIR</text>
    <text x="-140" y="3" text-anchor="end" font-family="{MONO_FONT}" font-size="8" font-weight="600" fill="#64748b">270°</text>
    <text x="140" y="3" text-anchor="start" font-family="{MONO_FONT}" font-size="8" font-weight="600" fill="#64748b">090°</text>

    <!-- 3 Tactical Radar Blips -->
    <g>
      <circle cx="-88" cy="-42" r="3.6" fill="#00f0ff" filter="url(#cyber-bloom)">
        <animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>
      </circle>
      <text x="-96" y="-46" text-anchor="end" font-family="{MONO_FONT}" font-size="8" font-weight="700" fill="#7dd3fc">SEC_PROBE</text>
    </g>
    <g>
      <circle cx="86" cy="32" r="3.8" fill="#f43f5e" filter="url(#cyber-bloom)">
        <animate attributeName="opacity" values="1;0.3;1" dur="1.7s" repeatCount="indefinite"/>
      </circle>
      <text x="95" y="35" text-anchor="start" font-family="{MONO_FONT}" font-size="8" font-weight="700" fill="#fda4af">AUTH_AUDIT</text>
    </g>
    <g>
      <circle cx="-18" cy="100" r="3.6" fill="#10b981" filter="url(#cyber-bloom)">
        <animate attributeName="opacity" values="1;0.35;1" dur="2.6s" repeatCount="indefinite"/>
      </circle>
      <text x="-10" y="114" text-anchor="middle" font-family="{MONO_FONT}" font-size="8" font-weight="700" fill="#6ee7b7">NET_GUARD</text>
    </g>
  </g>

  <!-- Live Telemetry Oscilloscope Strip -->
  <rect x="44" y="460" width="912" height="76" rx="10" fill="#030713" stroke="#162844" stroke-width="1"/>
  <text x="60" y="480" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" letter-spacing="1.5" fill="#38bdf8">LIVE TELEMETRY // KERNEL &amp; PACKET MONITOR · ZERO-TRUST ACTIVE</text>
  <text x="940" y="480" text-anchor="end" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" letter-spacing="1.4" fill="#10b981">ENTROPY: 7.984 · AES-256-GCM · ACTIVE</text>
  <line x1="60" y1="489" x2="940" y2="489" stroke="#0f1f38" stroke-width="0.9"/>

  <g clip-path="url(#wave-clip)">
    <line x1="46" y1="513" x2="954" y2="513" stroke="#0f1f38" stroke-width="0.8" stroke-dasharray="4 4"/>
    <g class="wave-c">
      <path d="{wave_rose}" fill="none" stroke="#f43f5e" stroke-opacity="0.6" stroke-width="1.2" stroke-dasharray="6 4"/>
    </g>
    <g class="wave-b">
      <path d="{wave_emerald}" fill="none" stroke="#10b981" stroke-opacity="0.72" stroke-width="1.4"/>
    </g>
    <g class="wave-a">
      <path d="{wave_cyan}" fill="none" stroke="#00f0ff" stroke-width="1.8" filter="url(#cyber-bloom)"/>
    </g>
  </g>

  <!-- Bottom Floating Glass Contact Dock -->
  <rect x="44" y="556" width="912" height="54" rx="27" fill="url(#dock-bg)" stroke="url(#dock-border)" stroke-width="1.1"/>
{dock_markup}

  <!-- Spec Footer -->
  <text x="500" y="644" text-anchor="middle" font-family="{MONO_FONT}" font-size="9.5" font-weight="600" letter-spacing="2.2" fill="#475569">{esc(config["footer_spec"])}</text>
</svg>
'''


def build_telemetry_svg(
    config: dict[str, Any], stats: dict[str, Any], synced_date: str
) -> str:
    # Choose the 4 most informative real KPIs:
    # Always show PUBLIC REPOS & CONTRIBUTIONS; automatically elevate TOTAL STARS / FOLLOWERS once non-zero,
    # while displaying ACTIVE SINCE & CORE STACK cleanly on Day 1 so every tile reflects real live data.
    lang_count = len(stats.get("languages", [])) or 5
    kpis = [
        (
            "PUBLIC REPOS",
            str(stats["public_repos"]),
            "VERIFIED",
            "#00f0ff",
        ),
        (
            "CONTRIBUTIONS",
            str(stats["contributions_year"]),
            "LAST 12M",
            "#10b981",
        ),
        (
            "TOTAL STARS" if stats["total_stars"] > 0 else "ACTIVE SINCE",
            str(stats["total_stars"])
            if stats["total_stars"] > 0
            else str(stats["active_since"]),
            "GITHUB" if stats["total_stars"] > 0 else "UTC+7",
            "#818cf8",
        ),
        (
            "FOLLOWERS" if stats["followers"] > 0 else "TECH LANGUAGES",
            str(stats["followers"])
            if stats["followers"] > 0
            else f"{lang_count}+",
            "NETWORK" if stats["followers"] > 0 else "INDEXED",
            "#f43f5e",
        ),
    ]

    tiles_markup = []
    tile_w = 224
    gap = 16
    start_x = 28
    for idx, (label, value, unit, accent) in enumerate(kpis):
        tx = start_x + idx * (tile_w + gap)
        tiles_markup.extend(
            [
                f'  <g>',
                f'    <clipPath id="kpi-clip-{idx}"><rect x="{tx}" y="46" width="{tile_w}" height="80" rx="10"/></clipPath>',
                f'    <rect x="{tx}" y="46" width="{tile_w}" height="80" rx="10" fill="#070d1b" stroke="#1e293b" stroke-width="1"/>',
                f'    <rect x="{tx}" y="46" width="{tile_w}" height="3" fill="{accent}" clip-path="url(#kpi-clip-{idx})"/>',
                f'    <text x="{tx + 16}" y="70" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" letter-spacing="1.4" fill="#64748b">{esc(label)}</text>',
                f'    <text x="{tx + tile_w - 16}" y="70" text-anchor="end" font-family="{MONO_FONT}" font-size="8.5" font-weight="700" letter-spacing="1" fill="{accent}">{esc(unit)}</text>',
                f'    <text x="{tx + 16}" y="110" font-family="{DISPLAY_FONT}" font-size="30" font-weight="900" letter-spacing="0.5" fill="#f8fafc">{esc(value)}</text>',
                f'  </g>',
            ]
        )

    # Segmented Language Bar & Legend
    languages = stats.get("languages", [])
    total_bar_w = 944.0
    bar_x = 28.0
    bar_segments = []
    legend_items = []
    leg_x = 28.0
    for idx, lang in enumerate(languages):
        pct = float(lang["percent"])
        seg_w = (
            (28.0 + total_bar_w - bar_x)
            if idx == len(languages) - 1
            else round(total_bar_w * pct / 100.0, 2)
        )
        col = lang["color"]
        bar_segments.append(
            f'    <rect x="{bar_x:.2f}" y="143" width="{max(2.0, seg_w):.2f}" height="7" fill="{col}"/>'
        )
        bar_x += seg_w

        legend_items.append(
            f'  <circle cx="{leg_x + 4:.1f}" cy="168" r="3.6" fill="{col}"/>'
        )
        txt = f'{lang["name"]} {int(round(pct))}%'
        legend_items.append(
            f'  <text x="{leg_x + 13:.1f}" y="171.5" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="#94a3b8">{esc(txt)}</text>'
        )
        leg_x += len(txt) * 7.2 + 34

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 190" width="100%" role="img" aria-label="{esc(config["username"])} Live GitHub Telemetry HUD">
  <defs>
    <linearGradient id="tel-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#040711"/>
      <stop offset="100%" stop-color="#010206"/>
    </linearGradient>
    <linearGradient id="tel-bezel" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.8"/>
      <stop offset="50%" stop-color="#6366f1" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0.8"/>
    </linearGradient>
    <radialGradient id="tel-glow-l" cx="12%" cy="15%" r="42%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="#00f0ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="tel-glow-r" cx="88%" cy="85%" r="42%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="tel-card-clip">
      <rect x="1" y="1" width="998" height="188" rx="16"/>
    </clipPath>
    <clipPath id="lang-bar-clip">
      <rect x="28" y="143" width="944" height="7" rx="3.5"/>
    </clipPath>
    <filter id="tel-bloom" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="1.8" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <g clip-path="url(#tel-card-clip)">
    <rect x="0" y="0" width="1000" height="190" fill="url(#tel-bg)"/>
    <rect x="0" y="0" width="1000" height="190" fill="url(#tel-glow-l)"/>
    <rect x="0" y="0" width="1000" height="190" fill="url(#tel-glow-r)"/>
  </g>
  <rect x="1" y="1" width="998" height="188" rx="16" fill="none" stroke="url(#tel-bezel)" stroke-width="1.3"/>
  <rect x="7" y="7" width="986" height="176" rx="12" fill="none" stroke="#1e293b" stroke-opacity="0.45" stroke-width="0.8"/>

  <!-- Header -->
  <circle cx="34" cy="25" r="3.8" fill="#10b981" filter="url(#tel-bloom)"/>
  <circle cx="34" cy="25" r="3.8" fill="none" stroke="#10b981" stroke-width="1">
    <animate attributeName="r" values="3.8;8;3.8" dur="2.1s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.8;0;0.8" dur="2.1s" repeatCount="indefinite"/>
  </circle>
  <text x="48" y="29" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="1.6" fill="#cbd5e1">LIVE TELEMETRY // GITHUB INFRASTRUCTURE</text>
  <text x="972" y="29" text-anchor="end" font-family="{MONO_FONT}" font-size="10" font-weight="600" letter-spacing="1.2" fill="#475569">SYNCED · {esc(synced_date)}</text>

  <!-- 4 KPI Tiles -->
{chr(10).join(tiles_markup)}

  <!-- Language Distribution Bar -->
  <rect x="28" y="143" width="944" height="7" rx="3.5" fill="#0f172a"/>
  <g clip-path="url(#lang-bar-clip)">
{chr(10).join(bar_segments)}
  </g>

  <!-- Language Legend -->
{chr(10).join(legend_items)}
</svg>
'''


def build_featured_svg(config: dict[str, Any], featured: list[dict[str, Any]]) -> str:
    card_w = 304
    card_h = 140
    gap_x = 16
    gap_y = 16
    start_x = 28
    start_y = 50

    cards_markup = []
    for idx, repo in enumerate(featured[:6]):
        col = idx % 3
        row = idx // 3
        cx = start_x + col * (card_w + gap_x)
        cy = start_y + row * (card_h + gap_y)
        accent = repo["accent"]
        badge_txt = repo["badge"]
        badge_w = max(62, int(len(badge_txt) * 5.8 + 16))
        badge_x = cx + card_w - 14 - badge_w

        cards_markup.extend(
            [
                f'  <g>',
                f'    <clipPath id="repo-clip-{idx}"><rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="12"/></clipPath>',
                f'    <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="12" fill="#070d1b" stroke="#1e293b" stroke-width="1"/>',
                f'    <rect x="{cx}" y="{cy}" width="{card_w}" height="3" fill="{accent}" clip-path="url(#repo-clip-{idx})"/>',
                f'    <text x="{cx + 16}" y="{cy + 30}" font-family="{DISPLAY_FONT}" font-size="14.5" font-weight="800" fill="#f8fafc">{esc(repo["name"])}</text>',
                f'    <rect x="{badge_x}" y="{cy + 15}" width="{badge_w}" height="20" rx="10" fill="{hex_to_rgba(accent, 0.13)}" stroke="{hex_to_rgba(accent, 0.45)}" stroke-width="0.9"/>',
                f'    <text x="{badge_x + badge_w / 2:.1f}" y="{cy + 28.5}" text-anchor="middle" font-family="{MONO_FONT}" font-size="8.6" font-weight="700" letter-spacing="0.6" fill="{accent}">{esc(badge_txt)}</text>',
                f'    <text x="{cx + 16}" y="{cy + 58}" font-family="{DISPLAY_FONT}" font-size="11.3" fill="#cbd5e1">{esc(repo["line1"])}</text>',
                f'    <text x="{cx + 16}" y="{cy + 78}" font-family="{MONO_FONT}" font-size="10" fill="#64748b">{esc(repo["line2"])}</text>',
                f'    <line x1="{cx + 16}" y1="{cy + 98}" x2="{cx + card_w - 16}" y2="{cy + 98}" stroke="#1e293b" stroke-width="0.9"/>',
                f'    <circle cx="{cx + 21}" cy="{cy + 119}" r="3.8" fill="{accent}"/>',
                f'    <text x="{cx + 31}" y="{cy + 122.5}" font-family="{MONO_FONT}" font-size="10.2" font-weight="600" fill="#94a3b8">{esc(repo["language"])}</text>',
                f'    <text x="{cx + card_w - 16}" y="{cy + 122.5}" text-anchor="end" font-family="{MONO_FONT}" font-size="10.2" font-weight="600" fill="#94a3b8">★ {repo["stars"]}  ⑂ {repo["forks"]}</text>',
                f'  </g>',
            ]
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 374" width="100%" role="img" aria-label="{esc(config["username"])} Flagship Public Repositories Showcase">
  <defs>
    <linearGradient id="feat-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#040711"/>
      <stop offset="100%" stop-color="#010206"/>
    </linearGradient>
    <linearGradient id="feat-bezel" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.82"/>
      <stop offset="48%" stop-color="#6366f1" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="#f43f5e" stop-opacity="0.78"/>
    </linearGradient>
    <radialGradient id="feat-glow-l" cx="14%" cy="12%" r="44%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#00f0ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="feat-glow-r" cx="88%" cy="88%" r="46%">
      <stop offset="0%" stop-color="#f43f5e" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#f43f5e" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="feat-card-clip">
      <rect x="1" y="1" width="998" height="372" rx="16"/>
    </clipPath>
    <filter id="feat-bloom" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="1.8" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <g clip-path="url(#feat-card-clip)">
    <rect x="0" y="0" width="1000" height="374" fill="url(#feat-bg)"/>
    <rect x="0" y="0" width="1000" height="374" fill="url(#feat-glow-l)"/>
    <rect x="0" y="0" width="1000" height="374" fill="url(#feat-glow-r)"/>
  </g>
  <rect x="1" y="1" width="998" height="372" rx="16" fill="none" stroke="url(#feat-bezel)" stroke-width="1.3"/>
  <rect x="7" y="7" width="986" height="360" rx="12" fill="none" stroke="#1e293b" stroke-opacity="0.45" stroke-width="0.8"/>

  <!-- Header -->
  <circle cx="34" cy="26" r="3.8" fill="#00f0ff" filter="url(#feat-bloom)"/>
  <text x="48" y="30" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="1.6" fill="#cbd5e1">DEPLOYED ARSENAL // FLAGSHIP PUBLIC SYSTEMS</text>
  <text x="972" y="30" text-anchor="end" font-family="{MONO_FONT}" font-size="10" font-weight="600" letter-spacing="1.2" fill="#475569">6 VERIFIED PUBLIC REPOSITORIES · {esc(config["username"].upper())}</text>

  <!-- 2x3 Flagship Repository Cards -->
{chr(10).join(cards_markup)}
</svg>
'''


def build_initial_snake_svg(username: str) -> str:
    """
    Initial Cyberdeck Contribution Snake SVG so the profile looks alive immediately.
    Once `.github/workflows/snake.yml` runs on GitHub Actions, Platane/snk replaces this
    automatically with your real live contribution graph snake every 12 hours.
    """
    rng = random.Random(4242)
    cols, rows = 52, 7
    cell = 13
    gap = 4
    step = cell + gap
    origin_x = 58
    origin_y = 38
    palette = ["#111827", "#3a1230", "#7d1f63", "#c23a9b", "#ff5cf2"]

    cells_svg = []
    for c in range(cols):
        for r in range(rows):
            x = origin_x + c * step
            y = origin_y + r * step
            # Weighted activity pattern
            roll = rng.random()
            lvl = 0 if roll < 0.56 else (1 if roll < 0.74 else (2 if roll < 0.87 else (3 if roll < 0.95 else 4)))
            fill = palette[lvl]
            cells_svg.append(
                f'    <rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{fill}"/>'
            )

    # Smooth serpentine snake path across the grid
    snake_pts = [
        (0, 3), (8, 3), (8, 1), (18, 1), (18, 5), (29, 5), (29, 2), (40, 2), (40, 4), (51, 4)
    ]
    path_parts = []
    for i, (c, r) in enumerate(snake_pts):
        px = origin_x + c * step + cell / 2
        py = origin_y + r * step + cell / 2
        path_parts.append(f"{'M' if i == 0 else 'L'} {px:.1f},{py:.1f}")
    snake_path = " ".join(path_parts)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 184" width="100%" role="img" aria-label="{esc(username)} Cyberdeck Contribution Graph Snake">
  <defs>
    <linearGradient id="snk-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#040711"/>
      <stop offset="100%" stop-color="#010206"/>
    </linearGradient>
    <linearGradient id="snk-bezel" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="#7d1f63" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#ff5cf2" stop-opacity="0.75"/>
    </linearGradient>
    <filter id="snk-glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect x="1" y="1" width="998" height="182" rx="16" fill="url(#snk-bg)" stroke="url(#snk-bezel)" stroke-width="1.2"/>
  <text x="58" y="24" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" letter-spacing="1.6" fill="#94a3b8">CONTRIBUTION MATRIX // CYBERDECK SNAKE · AUTO-SYNCED VIA GITHUB ACTIONS</text>
  <text x="940" y="24" text-anchor="end" font-family="{MONO_FONT}" font-size="9.2" font-weight="600" letter-spacing="1.2" fill="#22d3ee">@{esc(username)}</text>

  <!-- Contribution Matrix Cells -->
  <g>
{chr(10).join(cells_svg)}
  </g>

  <!-- Animated Glowing Cyan Snake -->
  <path d="{snake_path}" fill="none" stroke="#22d3ee" stroke-opacity="0.22" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="{snake_path}" fill="none" stroke="#22d3ee" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="92 1250" filter="url(#snk-glow)">
    <animate attributeName="stroke-dashoffset" from="1342" to="0" dur="8.5s" repeatCount="indefinite"/>
  </path>

  <!-- Legend -->
  <text x="805" y="170" font-family="{MONO_FONT}" font-size="9" fill="#64748b">LESS</text>
  <rect x="836" y="162" width="10" height="10" rx="2" fill="#111827"/>
  <rect x="850" y="162" width="10" height="10" rx="2" fill="#3a1230"/>
  <rect x="864" y="162" width="10" height="10" rx="2" fill="#7d1f63"/>
  <rect x="878" y="162" width="10" height="10" rx="2" fill="#c23a9b"/>
  <rect x="892" y="162" width="10" height="10" rx="2" fill="#ff5cf2"/>
  <text x="938" y="170" text-anchor="end" font-family="{MONO_FONT}" font-size="9" fill="#64748b">MORE</text>
</svg>
'''


def shield_encode(text: str) -> str:
    return urllib.parse.quote(text.replace("-", "--").replace("_", "__").replace(" ", "_"), safe="")


def build_readme_md(config: dict[str, Any]) -> str:
    username = config["username"]
    repo_badges = []
    for repo in config["featured_repos"][:6]:
        name = repo["name"]
        badge_val = repo["badge"].replace(" · ", " ")
        logo = repo.get("logo", "github")
        color = repo["accent"].lstrip("#")
        url = f"https://github.com/{username}/{name}"
        img = (
            f"https://img.shields.io/badge/{shield_encode(name)}-{shield_encode(badge_val)}"
            f"-040711?style=for-the-badge&logo={logo}&logoColor={color}&labelColor=070d1b"
        )
        repo_badges.append(f'  <a href="{url}"><img src="{img}" alt="{esc(name)}"/></a>')

    contact_order = ["github", "portfolio", "email", "telegram", "facebook"]
    contact_badges = []
    for key in contact_order:
        c = config["contacts"][key]
        img = (
            f"https://img.shields.io/badge/{urllib.parse.quote(c['badge_label'], safe='')}-"
            f"{urllib.parse.quote(c['badge_value'], safe='@.-_')}-040711"
            f"?style=for-the-badge&logo={c['logo']}&logoColor={c['color']}&labelColor=070d1b"
        )
        contact_badges.append(
            f'  <a href="{c["url"]}"><img src="{img}" alt="{esc(c["badge_label"])}"/></a>'
        )

    return f'''<!-- ════════════════════════════════════════════════════════════════ -->
<!-- {username} · {config["display_name"]} · Sovereign Cyberdeck Profile      -->
<!-- Edit profile.config.json to update links, skills & bio anytime   -->
<!-- ════════════════════════════════════════════════════════════════ -->

<div align="center">
  <img src="assets/header.svg" width="100%" alt="{esc(config["display_name"])} ({username}) — Sovereign Cyberdeck Architecture"/>
</div>

<br/>

<div align="center">
  <img src="assets/telemetry.svg" width="100%" alt="{username.upper()} Live GitHub Telemetry HUD"/>
</div>

<br/>

<div align="center">
  <img src="assets/featured.svg" width="100%" alt="{username.upper()} Flagship Public Repositories Showcase"/>
</div>

<p align="center">
{chr(10).join(repo_badges)}
</p>

<br/>

<div align="center">
  <img src="assets/snake.svg" width="100%" alt="{username.upper()} Cyberdeck Contribution Graph Snake"/>
</div>

<br/>

<!-- TODO: Cập nhật các link Portfolio, Email, Telegram, Facebook thật của bạn trong profile.config.json hoặc trực tiếp bên dưới -->
<p align="center">
{chr(10).join(contact_badges)}
</p>
'''


def build_security_txt(config: dict[str, Any]) -> str:
    username = config["username"]
    email_url = config["contacts"]["email"]["url"]
    portfolio_url = config["contacts"]["portfolio"]["url"].rstrip("/")
    expires = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=365)).strftime(
        "%Y-%m-%dT23:59:59.000Z"
    )
    return f"""# RFC 9116 Security Disclosure Policy for {config["display_name"]} ({username})
# Replace placeholder email & portfolio URL in profile.config.json
Contact: {email_url}
Canonical: https://github.com/{username}/{username}/blob/main/.well-known/security.txt
Policy: {portfolio_url}/
Preferred-Languages: vi, en
Expires: {expires}
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Sovereign Cyberdeck SVGs for tmqahihi")
    parser.add_argument("--offline", action="store_true", help="Skip GitHub API calls and use fallback stats")
    parser.add_argument("--init-snake", action="store_true", help="Write initial animated snake.svg")
    parser.add_argument("--sync-readme", action="store_true", help="Regenerate README.md from profile.config.json")
    parser.add_argument("--sync-security", action="store_true", help="Regenerate .well-known/security.txt")
    parser.add_argument("--sync-all", action="store_true", help="Regenerate SVGs, README.md, and security.txt")
    args = parser.parse_args()

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = config["username"]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    synced_date = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d UTC")

    if args.offline:
        stats = dict(config["fallback_stats"])
        stats["active_since"] = config.get("active_since", 2023)
        featured = [dict(r) for r in config["featured_repos"]]
    else:
        stats, featured = fetch_live_github_data(username, config, token)

    (ASSETS_DIR / "header.svg").write_text(build_header_svg(config), encoding="utf-8")
    (ASSETS_DIR / "telemetry.svg").write_text(
        build_telemetry_svg(config, stats, synced_date), encoding="utf-8"
    )
    (ASSETS_DIR / "featured.svg").write_text(
        build_featured_svg(config, featured), encoding="utf-8"
    )

    snake_path = ASSETS_DIR / "snake.svg"
    if args.init_snake or not snake_path.exists():
        snake_path.write_text(build_initial_snake_svg(username), encoding="utf-8")

    if args.sync_all or args.sync_readme:
        (ROOT / "README.md").write_text(build_readme_md(config), encoding="utf-8")

    if args.sync_all or args.sync_security:
        wk = ROOT / ".well-known"
        wk.mkdir(parents=True, exist_ok=True)
        (wk / "security.txt").write_text(build_security_txt(config), encoding="utf-8")

    print(f"[ok] Generated Sovereign Cyberdeck assets for @{username} ({synced_date})")


if __name__ == "__main__":
    main()
