#!/usr/bin/env python3
"""Generate theme-aware animated SVG panels for Munib115's GitHub profile README.

Design direction follows unslop by Damir Sokolovsky (@heydamir, CC BY 4.0):
- 4px grid spacing and nested border radii
- Tinted midnight-ink neutral ramp derived from assets/header.gif
- Single warm dusk-amber accent (#E8A85A dark / #A65E08 light)
- Sentence-case labels, weights 400-500, tabular figures
- Compositor-friendly animations gated behind prefers-reduced-motion
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    repositories(first: 60, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        homepageUrl
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#0D131D",
        "surface": "#141C28",
        "raised": "#1A2433",
        "border": "#232E3F",
        "grid": "#1B2432",
        "text_primary": "#EEF0F5",
        "text_secondary": "#A3ACB9",
        "text_muted": "#7D8799",
        "accent": "#E8A85A",
        "accent_soft": "#E8A85A",
        "accent_trace": "#F6CFA0",
        "accent_fill_opacity": "0.14",
        "bar_muted": "#1F2A3B",
        "live": "#4CC38A",
        "tag_bg": "#151E2B",
        "tag_border": "#243044",
    },
    "light": {
        "bg": "#FFFFFF",
        "surface": "#F7F9FC",
        "raised": "#EEF2F7",
        "border": "#DFE5EE",
        "grid": "#ECEFF5",
        "text_primary": "#111827",
        "text_secondary": "#4B5565",
        "text_muted": "#646E82",
        "accent": "#A65E08",
        "accent_soft": "#C97A16",
        "accent_trace": "#8A4B04",
        "accent_fill_opacity": "0.11",
        "bar_muted": "#E3E8F0",
        "live": "#16A34A",
        "tag_bg": "#F3F6FA",
        "tag_border": "#DCE3ED",
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, 'SFMono-Regular', 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Uniform 24x24 viewBox monochrome paths for toolkit icons
ICON_PATHS = {
    "typescript": "M1.125 0C.502 0 0 .502 0 1.125v21.75C0 23.498.502 24 1.125 24h21.75c.623 0 1.125-.502 1.125-1.125V1.125C24 .502 23.498 0 22.875 0zm17.363 9.75c.612 0 1.154.037 1.627.111a6.38 6.38 0 0 1 1.306.34v2.458a3.95 3.95 0 0 0-.643-.361 5.093 5.093 0 0 0-.717-.26 5.453 5.453 0 0 0-1.426-.2c-.3 0-.573.028-.819.086a2.1 2.1 0 0 0-.623.242c-.17.104-.3.229-.393.374a.888.888 0 0 0-.14.49c0 .196.053.373.156.529.104.156.252.304.443.444s.423.276.696.41c.273.135.582.274.926.416.47.197.892.407 1.266.628.374.222.695.473.963.753.268.279.472.598.614.957.142.359.214.776.214 1.253 0 .657-.125 1.21-.373 1.656a3.033 3.033 0 0 1-1.012 1.085 4.38 4.38 0 0 1-1.487.596c-.566.12-1.163.18-1.79.18a9.916 9.916 0 0 1-1.84-.164 5.544 5.544 0 0 1-1.512-.493v-2.63a5.033 5.033 0 0 0 3.237 1.2c.333 0 .624-.03.872-.09.249-.06.456-.144.623-.25.166-.108.29-.234.373-.38a1.023 1.023 0 0 0-.074-1.089 2.12 2.12 0 0 0-.537-.5 5.597 5.597 0 0 0-.807-.444 27.72 27.72 0 0 0-1.007-.436c-.918-.383-1.602-.852-2.053-1.405-.45-.553-.676-1.222-.676-2.005 0-.614.123-1.141.369-1.582.246-.441.58-.804 1.004-1.089a4.494 4.494 0 0 1 1.47-.629 7.536 7.536 0 0 1 1.77-.201zm-15.113.188h9.563v2.166H9.506v9.646H6.789v-9.646H3.375z",
    "javascript": "M0 0h24v24H0V0zm22.034 18.276c-.175-1.095-.888-2.015-3.003-2.873-.736-.345-1.554-.585-1.797-1.14-.091-.33-.105-.51-.046-.705.15-.646.915-.84 1.515-.66.39.12.75.42.976.9 1.034-.676 1.034-.676 1.755-1.125-.27-.42-.404-.601-.586-.78-.63-.705-1.469-1.065-2.834-1.034l-.705.089c-.676.165-1.32.525-1.71 1.005-1.14 1.291-.811 3.541.569 4.471 1.365 1.02 3.361 1.244 3.616 2.205.24 1.17-.87 1.545-1.966 1.41-.811-.18-1.26-.586-1.755-1.336l-1.83 1.051c.21.48.45.689.81 1.109 1.74 1.756 6.09 1.666 6.871-1.004.029-.09.24-.705.074-1.65l.046.067zm-8.983-7.245h-2.248c0 1.938-.009 3.864-.009 5.805 0 1.232.063 2.363-.138 2.711-.33.689-1.18.601-1.566.48-.396-.196-.597-.466-.83-.855-.063-.105-.11-.196-.127-.196l-1.825 1.125c.305.63.75 1.172 1.324 1.517.855.51 2.004.675 3.207.405.783-.226 1.458-.691 1.811-1.411.51-.93.402-2.07.397-3.346.012-2.054 0-4.109 0-6.179l.004-.056z",
    "react": "M14.23 12.004a2.236 2.236 0 0 1-2.235 2.236 2.236 2.236 0 0 1-2.236-2.236 2.236 2.236 0 0 1 2.235-2.236 2.236 2.236 0 0 1 2.236 2.236zm2.648-10.69c-1.346 0-3.107.96-4.888 2.622-1.78-1.653-3.542-2.602-4.887-2.602-.41 0-.783.093-1.106.278-1.375.793-1.683 3.264-.973 6.365C1.98 8.917 0 10.42 0 12.004c0 1.59 1.99 3.097 5.043 4.03-.704 3.113-.39 5.588.988 6.38.32.187.69.275 1.102.275 1.345 0 3.107-.96 4.888-2.624 1.78 1.654 3.542 2.603 4.887 2.603.41 0 .783-.09 1.106-.275 1.374-.792 1.683-3.263.973-6.365C22.02 15.096 24 13.59 24 12.004c0-1.59-1.99-3.097-5.043-4.032.704-3.11.39-5.587-.988-6.38-.318-.184-.688-.277-1.092-.278zm-.005 1.09v.006c.225 0 .406.044.558.127.666.382.955 1.835.73 3.704-.054.46-.142.945-.25 1.44-.96-.236-2.006-.417-3.107-.534-.66-.905-1.345-1.727-2.035-2.447 1.592-1.48 3.087-2.292 4.105-2.295zm-9.77.02c1.012 0 2.514.808 4.11 2.28-.686.72-1.37 1.537-2.02 2.442-1.107.117-2.154.298-3.113.538-.112-.49-.195-.964-.254-1.42-.23-1.868.054-3.32.714-3.707.19-.09.4-.127.563-.132zm4.882 3.05c.455.468.91.992 1.36 1.564-.44-.02-.89-.034-1.345-.034-.46 0-.915.01-1.36.034.44-.572.895-1.096 1.345-1.565zM12 8.1c.74 0 1.477.034 2.202.093.406.582.802 1.203 1.183 1.86.372.64.71 1.29 1.018 1.946-.308.655-.646 1.31-1.013 1.95-.38.66-.773 1.288-1.18 1.87-.728.063-1.466.098-2.21.098-.74 0-1.477-.035-2.202-.093-.406-.582-.802-1.204-1.183-1.86-.372-.64-.71-1.29-1.018-1.946.303-.657.646-1.313 1.013-1.954.38-.66.773-1.286 1.18-1.868.728-.064 1.466-.098 2.21-.098zm-3.635.254c-.24.377-.48.763-.704 1.16-.225.39-.435.782-.635 1.174-.265-.656-.49-1.31-.676-1.947.64-.15 1.315-.283 2.015-.386zm7.26 0c.695.103 1.365.23 2.006.387-.18.632-.405 1.282-.66 1.933-.2-.39-.41-.783-.64-1.174-.225-.392-.465-.774-.705-1.146zm3.063.675c.484.15.944.317 1.375.498 1.732.74 2.852 1.708 2.852 2.476-.005.768-1.125 1.74-2.857 2.475-.42.18-.88.342-1.355.493-.28-.958-.646-1.956-1.1-2.98.45-1.017.81-2.01 1.085-2.964zm-13.395.004c.278.96.645 1.957 1.1 2.98-.45 1.017-.812 2.01-1.086 2.964-.484-.15-.944-.318-1.37-.5-1.732-.737-2.852-1.706-2.852-2.474 0-.768 1.12-1.742 2.852-2.476.42-.18.88-.342 1.356-.494zm11.678 4.28c.265.657.49 1.312.676 1.948-.64.157-1.316.29-2.016.39.24-.375.48-.762.705-1.158.225-.39.435-.788.636-1.18zm-9.945.02c.2.392.41.783.64 1.175.23.39.465.772.705 1.143-.695-.102-1.365-.23-2.006-.386.18-.63.406-1.282.66-1.933zM17.92 16.32c.112.493.2.968.254 1.423.23 1.868-.054 3.32-.714 3.708-.147.09-.338.128-.563.128-1.012 0-2.514-.807-4.11-2.28.686-.72 1.37-1.536 2.02-2.44 1.107-.118 2.154-.3 3.113-.54zm-11.83.01c.96.234 2.006.415 3.107.532.66.905 1.345 1.727 2.035 2.446-1.595 1.483-3.092 2.295-4.11 2.295-.22-.005-.406-.05-.553-.132-.666-.38-.955-1.834-.73-3.703.054-.46.142-.944.25-1.438zm4.56.64c.44.02.89.034 1.345.034.46 0 .915-.01 1.36-.034-.44.572-.895-1.095-1.345 1.565-.455-.47-.91-.993-1.36-1.565z",
    "nextjs": "M18.665 21.978C16.758 23.255 14.465 24 12 24 5.377 24 0 18.623 0 12S5.377 0 12 0s12 5.377 12 12c0 3.583-1.574 6.801-4.067 9.001L9.219 7.2H7.2v9.596h1.615V9.251l9.85 12.727Zm-3.332-8.533 1.6 2.061V7.2h-1.6v6.245Z",
    "supabase": "M11.9 1.036c-.015-.986-1.26-1.41-1.874-.637L.764 12.05C-.33 13.427.65 15.455 2.409 15.455h9.579l.113 7.51c.014.985 1.259 1.408 1.873.636l9.262-11.653c1.093-1.375.113-3.403-1.645-3.403h-9.642z",
    "kotlin": "M24 24H0V0h24L12 12Z",
    "compose": "M12.135.003a2.577 2.577 0 0 0-1.42.344L2.55 5.06a2.577 2.577 0 0 0-.953.967l3.957 2.17a1.765 1.765 0 0 1 .603-.588l4.951-2.86a1.761 1.761 0 0 1 1.76 0l4.951 2.86a1.753 1.753 0 0 1 .526.46l3.921-2.265a2.577 2.577 0 0 0-.816-.744L13.291.347a2.577 2.577 0 0 0-1.152-.34Zm-.145 4.912a1.36 1.36 0 0 0-.68.182L6.36 7.953a1.345 1.345 0 0 0-.454.435l1.92 1.055a1.05 1.05 0 0 1 .31-.275l3.34-1.928a1.054 1.054 0 0 1 1.051 0l3.336 1.928a1.066 1.066 0 0 1 .238.199l.018-.01-.002-.002 1.877-1.08a1.353 1.353 0 0 0-.373-.322l-4.95-2.86a1.357 1.357 0 0 0-.68-.178Zm10.432 1.149-3.92 2.26a1.757 1.757 0 0 1 .2.812v5.715c0 .627-.332 1.21-.88 1.528l-4.95 2.86a1.761 1.761 0 0 1-.64.214v4.524a2.577 2.577 0 0 0 1.059-.313l8.162-4.713a2.577 2.577 0 0 0 1.289-2.23V7.297a2.577 2.577 0 0 0-.318-1.228Zm-20.937.238a2.577 2.577 0 0 0-.227.99v9.43c0 .918.491 1.767 1.293 2.229l8.162 4.713a2.57 2.57 0 0 0 1.225.336v-4.531a1.761 1.761 0 0 1-.833-.235L6.156 16.38a1.765 1.765 0 0 1-.877-1.528V9.136a1.776 1.776 0 0 1 .131-.676Zm16.67 2.223-1.89 1.092a1.058 1.058 0 0 1 .124.46v3.856c0 .378-.2.72-.526.907l-3.336 1.93a1.04 1.04 0 0 1-.295.107v2.17c.152-.027.304-.078.44-.157l4.949-2.859a1.36 1.36 0 0 0 .68-1.18V9.136a1.36 1.36 0 0 0-.147-.607Zm-12.387.13a1.36 1.36 0 0 0-.088.481v5.715a1.36 1.36 0 0 0 .68 1.18l4.95 2.86c.194.112.412.166.627.177v-2.174a1.054 1.054 0 0 1-.46-.123L8.14 14.843a1.054 1.054 0 0 1-.532-.908v-3.853a.99.99 0 0 1 .077-.38l-.034-.013z",
    "python": "M11.914 0C5.82 0 6.2 2.656 6.2 2.656l.007 2.752h5.814v.826H3.9S0 5.789 0 11.969c0 6.18 3.403 5.96 3.403 5.96h2.03v-2.867s-.109-3.42 3.35-3.42h5.766s3.24.052 3.24-3.148V3.202S18.28 0 11.914 0zM8.708 1.85c.578 0 1.046.47 1.046 1.052 0 .581-.468 1.051-1.046 1.051-.579 0-1.046-.47-1.046-1.051 0-.582.467-1.052 1.046-1.052zm3.378 22.15c6.094 0 5.714-2.656 5.714-2.656l-.007-2.752h-5.814v-.826h8.121S24 18.211 24 12.031c0-6.18-3.403-5.96-3.403-5.96h-2.03v2.867s.109 3.42-3.35 3.42H9.451s-3.24-.052-3.24 3.148v5.292S5.72 24 12.086 24zm3.206-1.85c-.578 0-1.046-.47-1.046-1.052 0-.581.468-1.051 1.046-1.051.579 0 1.046.47 1.046 1.051 0 .582-.467 1.052-1.046 1.052z",
    "fastapi": "M12 0C5.375 0 0 5.375 0 12c0 6.627 5.375 12 12 12 6.626 0 12-5.373 12-12 0-6.625-5.373-12-12-12zm-.624 21.62v-7.528H7.19L13.203 2.38v7.528h4.029L11.376 21.62z",
    "sqlite": "M21.678 1.5c-.98 0-2.012.596-3.035 1.727-1.44 1.594-2.79 4.13-3.71 6.96-.418 1.287-.74 2.578-.955 3.776l-.775.542c.22-1.35.612-2.97 1.158-4.544-.907.882-1.693 1.988-2.228 3.218-.47 1.08-.764 2.21-.89 3.31l-.712.5c.074-.965.28-1.996.618-2.987-1.267 1.37-2.017 3.196-2.017 5.198 0 1.215.27 2.228.745 3.3h1.07c-.29-.89-.447-1.71-.447-2.55 0-1.57.53-2.96 1.49-3.98l12.31-8.62c.936-2.61 1.17-4.74.228-5.51-.25-.205-.543-.34-.85-.34zM3.75 3A1.75 1.75 0 0 0 2 4.75v14.5C2 20.216 2.784 21 3.75 21h4.1c-.31-.82-.48-1.63-.48-2.5 0-.34.028-.675.08-1H4V5h11.12c.46-.71.95-1.38 1.47-1.96A1.74 1.74 0 0 0 16.25 3H3.75z",
    "nodejs": "M11.998 24c-.321 0-.641-.084-.922-.247l-2.936-1.737c-.438-.245-.224-.332-.08-.383.585-.203.703-.25 1.328-.604.065-.037.151-.023.218.017l2.256 1.339c.082.045.197.045.272 0l8.795-5.076c.082-.047.134-.141.134-.238V6.921c0-.099-.052-.192-.137-.242l-8.791-5.072c-.081-.047-.189-.047-.271 0L3.075 6.68c-.085.049-.139.144-.139.243v10.15c0 .097.054.189.139.235l2.409 1.392c1.307.654 2.108-.116 2.108-.89V7.787c0-.142.114-.253.256-.253h1.115c.139 0 .255.111.255.253v10.021c0 1.745-.95 2.745-2.604 2.745-.508 0-.909 0-2.026-.551L2.28 18.675c-.57-.329-.922-.945-.922-1.604V6.921c0-.659.353-1.275.922-1.603l8.795-5.082c.557-.315 1.296-.315 1.848 0l8.794 5.082c.57.329.924.944.924 1.603v10.15c0 .659-.354 1.273-.924 1.604l-8.794 5.078c-.28.163-.601.247-.925.247z",
}


def load_stats() -> dict:
    stats_file = os.environ.get("GITHUB_STATS_FILE")
    if stats_file and Path(stats_file).exists():
        raw = json.loads(Path(stats_file).read_text(encoding="utf-8"))
        return parse_graphql(raw["data"]["user"])

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    login = os.environ.get("GITHUB_LOGIN", "Munib115")
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "Munib115-Profile-Telemetry",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        return parse_graphql(raw["data"]["user"])

    raise RuntimeError("Set GITHUB_STATS_FILE or GITHUB_TOKEN to generate telemetry SVGs.")


def parse_graphql(user: dict) -> dict:
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    repos = user["repositories"]["nodes"]
    live_count = sum(1 for r in repos if (r.get("homepageUrl") or "").strip())

    weeks_raw = cal["weeks"][-16:]
    weekly = []
    for w in weeks_raw:
        days = w["contributionDays"]
        count = sum(d["contributionCount"] for d in days)
        start_date = days[0]["date"] if days else ""
        weekly.append({"count": count, "date": start_date})

    langs: dict[str, int] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in ("HTML", "CSS"):
                name = "CSS & HTML"
            langs[name] = langs.get(name, 0) + edge["size"]

    total_bytes = sum(langs.values()) or 1
    sorted_langs = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    top_langs = [
        {"name": name, "pct": round(size * 100 / total_bytes, 1)}
        for name, size in sorted_langs
    ]

    return {
        "total_contributions": cal["totalContributions"],
        "total_commits": cc["totalCommitContributions"],
        "total_repos": user["repositories"]["totalCount"],
        "live_deployments": live_count,
        "weekly": weekly,
        "languages": top_langs,
        "updated": dt.date.today().strftime("%b %Y"),
    }


def monotone_cubic_svg_path(points: list[tuple[float, float]]) -> str:
    """Build a Fritsch-Carlson monotone cubic Bezier SVG path (never overshoots baseline)."""
    n = len(points)
    if n == 0:
        return ""
    if n == 1:
        return f"M {points[0][0]:.1f} {points[0][1]:.1f}"

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    dxs = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dys = [ys[i + 1] - ys[i] for i in range(n - 1)]
    secants = [dys[i] / dxs[i] if dxs[i] != 0 else 0.0 for i in range(n - 1)]

    tangents = [0.0] * n
    tangents[0] = secants[0]
    tangents[-1] = secants[-1]
    for i in range(1, n - 1):
        if secants[i - 1] * secants[i] <= 0:
            tangents[i] = 0.0
        else:
            tangents[i] = (secants[i - 1] + secants[i]) / 2.0

    for i in range(n - 1):
        if secants[i] == 0.0:
            tangents[i] = 0.0
            tangents[i + 1] = 0.0
        else:
            alpha = tangents[i] / secants[i]
            beta = tangents[i + 1] / secants[i]
            hypot = math.hypot(alpha, beta)
            if hypot > 3.0:
                tau = 3.0 / hypot
                tangents[i] = tau * alpha * secants[i]
                tangents[i + 1] = tau * beta * secants[i]

    d = [f"M {xs[0]:.1f} {ys[0]:.1f}"]
    for i in range(n - 1):
        h = dxs[i] / 3.0
        cp1x = xs[i] + h
        cp1y = ys[i] + tangents[i] * h
        cp2x = xs[i + 1] - h
        cp2y = ys[i + 1] - tangents[i + 1] * h
        d.append(f"C {cp1x:.1f} {cp1y:.1f}, {cp2x:.1f} {cp2y:.1f}, {xs[i + 1]:.1f} {ys[i + 1]:.1f}")
    return " ".join(d)


def build_status_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 56" width="1080" height="56" role="img" aria-label="Status: Open to junior roles and internships. Virtual University of Pakistan (UTC+5). Current focus: Node.js, Express, REST APIs and SQL design.">
  <title>Current status and engineering focus</title>
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; font-variant-numeric: tabular-nums; }}
    .cell {{ opacity: 1; }}
    .pulse-ring {{ opacity: 0; }}
    .cursor {{ opacity: 1; }}
    @media (prefers-reduced-motion: no-preference) {{
      .cell {{
        opacity: 0;
        transform: translateY(6px);
        animation: enter 420ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      .c1 {{ animation-delay: 40ms; }}
      .c2 {{ animation-delay: 100ms; }}
      .c3 {{ animation-delay: 160ms; }}
      .pulse-ring {{
        transform-box: fill-box;
        transform-origin: center;
        animation: pulse 3.2s cubic-bezier(0.22, 1, 0.36, 1) infinite;
      }}
      .cursor {{
        animation: blink 1.4s steps(2, start) infinite;
      }}
    }}
    @keyframes enter {{
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes pulse {{
      0% {{ opacity: 0.55; transform: scale(1); }}
      70% {{ opacity: 0; transform: scale(2.4); }}
      100% {{ opacity: 0; transform: scale(2.4); }}
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0.2; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="1079" height="55" rx="13.5" fill="{t['bg']}" stroke="{t['border']}" />

  <!-- Column 1: Availability -->
  <g class="cell c1">
    <circle class="pulse-ring" cx="32" cy="28" r="4.5" fill="{t['live']}" />
    <circle cx="32" cy="28" r="4" fill="{t['live']}" />
    <text x="48" y="33" class="sans" font-size="13.5" font-weight="500" fill="{t['text_primary']}">Open to junior roles &amp; internships</text>
  </g>

  <line x1="316" y1="16" x2="316" y2="40" stroke="{t['border']}" />

  <!-- Column 2: University & Timezone -->
  <g class="cell c2">
    <text x="340" y="33" class="sans" font-size="13.5" font-weight="400" fill="{t['text_secondary']}">Virtual University of Pakistan</text>
    <text x="556" y="33" class="mono" font-size="12" font-weight="400" fill="{t['text_muted']}">PKT · UTC+5</text>
  </g>

  <line x1="664" y1="16" x2="664" y2="40" stroke="{t['border']}" />

  <!-- Column 3: Deterministic prompt + focus -->
  <g class="cell c3">
    <text x="688" y="32.5" class="mono" font-size="12.5" font-weight="500" fill="{t['accent']}">&gt;</text>
    <rect class="cursor" x="698" y="30" width="7" height="2" rx="1" fill="{t['accent']}" />
    <text x="716" y="33" class="sans" font-size="13.5" font-weight="400" fill="{t['text_primary']}">Focus: Node.js, Express, REST APIs &amp; SQL</text>
  </g>
</svg>
"""


def build_telemetry_svg(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    weekly = stats["weekly"]
    counts = [w["count"] for w in weekly]
    max_val = max(max(counts, default=1), 40)
    y_top_val = ((max_val + 9) // 10) * 10
    y_mid_val = y_top_val // 2

    chart_x0 = 56.0
    chart_x1 = 676.0
    chart_y0 = 148.0
    chart_y1 = 276.0
    chart_h = chart_y1 - chart_y0
    n = len(weekly)
    step_x = (chart_x1 - chart_x0) / max(1, n - 1)

    pts: list[tuple[float, float]] = []
    bars_svg = []
    peak_idx = max(range(n), key=lambda i: counts[i]) if n else 0

    for i, w in enumerate(weekly):
        cx = chart_x0 + i * step_x
        ratio = w["count"] / max(1, y_top_val)
        cy = chart_y1 - ratio * chart_h
        pts.append((cx, cy))

        bar_h = max(3.0, ratio * chart_h)
        bar_y = chart_y1 - bar_h
        is_peak = i == peak_idx
        bar_fill = t["accent_soft"] if is_peak else t["bar_muted"]
        bar_opacity = "0.38" if is_peak else "0.75"
        bars_svg.append(
            f'<rect class="bar" style="animation-delay:{120 + i * 24}ms" '
            f'x="{cx - 7:.1f}" y="{bar_y:.1f}" width="14" height="{bar_h:.1f}" rx="3" '
            f'fill="{bar_fill}" opacity="{bar_opacity}" />'
        )

    line_d = monotone_cubic_svg_path(pts)
    area_d = f"{line_d} L {pts[-1][0]:.1f} {chart_y1:.1f} L {pts[0][0]:.1f} {chart_y1:.1f} Z" if pts else ""

    peak_x, peak_y = pts[peak_idx]
    peak_val = counts[peak_idx]
    last_x, last_y = pts[-1]
    tag_y = max(124.0, peak_y - 28.0)

    def fmt_date(iso_str: str) -> str:
        if not iso_str:
            return ""
        return dt.date.fromisoformat(iso_str).strftime("%d %b")

    first_lbl = fmt_date(weekly[0]["date"]) if weekly else ""
    mid_lbl = fmt_date(weekly[n // 2]["date"]) if weekly else ""
    last_lbl = fmt_date(weekly[-1]["date"]) if weekly else ""

    lang_rows = []
    max_pct = max((l["pct"] for l in stats["languages"]), default=100.0)
    for idx, lang in enumerate(stats["languages"]):
        ry = 152 + idx * 32
        bar_track_w = 324.0
        fill_w = max(6.0, (lang["pct"] / max(1.0, max_pct)) * bar_track_w)
        bar_color = t["accent_soft"] if idx == 0 else (t["text_secondary"] if idx == 1 else t["text_muted"])
        bar_op = "0.95" if idx == 0 else ("0.55" if idx == 1 else "0.35")
        delay = 220 + idx * 55
        lang_rows.append(f"""
    <g class="fade" style="animation-delay:{delay}ms">
      <text x="732" y="{ry}" class="sans" font-size="13" font-weight="400" fill="{t['text_primary']}">{html.escape(lang['name'])}</text>
      <text x="1056" y="{ry}" text-anchor="end" class="mono" font-size="12" font-weight="400" fill="{t['text_muted']}">{lang['pct']:.1f}%</text>
      <rect x="732" y="{ry + 7}" width="{bar_track_w:.0f}" height="6" rx="3" fill="{t['raised']}" />
      <rect class="hbar" style="animation-delay:{delay + 60}ms; transform-origin: 732px {ry + 10}px;" x="732" y="{ry + 7}" width="{fill_w:.1f}" height="6" rx="3" fill="{bar_color}" opacity="{bar_op}" />
    </g>""")

    commit_share = round((stats["total_commits"] / max(1, stats["total_contributions"])) * 100)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 320" width="1080" height="320" role="img" aria-label="Engineering activity: {stats['total_contributions']} yearly contributions, {stats['total_commits']} commits across {stats['total_repos']} public repositories, 16-week commit chart and language breakdown.">
  <title>Engineering activity and language breakdown</title>
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['accent_soft']}" stop-opacity="{t['accent_fill_opacity']}" />
      <stop offset="100%" stop-color="{t['accent_soft']}" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; font-variant-numeric: tabular-nums; }}
    .num {{ font-family: {FONT_SANS}; font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}
    .trace-pulse {{ opacity: 0; }}
    @media (prefers-reduced-motion: no-preference) {{
      .stat {{
        opacity: 0;
        transform: translateY(8px);
        animation: rise 440ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      .s1 {{ animation-delay: 40ms; }}
      .s2 {{ animation-delay: 90ms; }}
      .s3 {{ animation-delay: 140ms; }}
      .bar {{
        transform-box: fill-box;
        transform-origin: center bottom;
        transform: scaleY(0);
        animation: growY 520ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      .trend-line {{
        stroke-dasharray: 1000;
        stroke-dashoffset: 1000;
        animation: drawLine 1100ms cubic-bezier(0.22, 1, 0.36, 1) 180ms forwards;
      }}
      .trace-pulse {{
        stroke-dasharray: 44 1000;
        stroke-dashoffset: 1044;
        animation: traceSweep 6.5s cubic-bezier(0.22, 1, 0.36, 1) 1.6s infinite;
      }}
      .trend-area {{
        opacity: 0;
        animation: fadeIn 600ms cubic-bezier(0.22, 1, 0.36, 1) 520ms forwards;
      }}
      .callout {{
        opacity: 0;
        transform: translateY(4px);
        animation: rise 380ms cubic-bezier(0.22, 1, 0.36, 1) 760ms forwards;
      }}
      .hbar {{
        transform: scaleX(0);
        animation: growX 560ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      .fade {{
        opacity: 0;
        transform: translateY(6px);
        animation: rise 420ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      .live-endpoint {{
        transform-box: fill-box;
        transform-origin: center;
        animation: beacon 3.4s cubic-bezier(0.22, 1, 0.36, 1) 1.2s infinite;
      }}
    }}
    @keyframes rise {{
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes growY {{
      to {{ transform: scaleY(1); }}
    }}
    @keyframes growX {{
      to {{ transform: scaleX(1); }}
    }}
    @keyframes drawLine {{
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes traceSweep {{
      0% {{ stroke-dashoffset: 1044; opacity: 0; }}
      8% {{ opacity: 0.9; }}
      48% {{ opacity: 0.9; }}
      58% {{ stroke-dashoffset: 0; opacity: 0; }}
      100% {{ stroke-dashoffset: 0; opacity: 0; }}
    }}
    @keyframes fadeIn {{
      to {{ opacity: 1; }}
    }}
    @keyframes beacon {{
      0% {{ opacity: 0.6; transform: scale(1); }}
      75% {{ opacity: 0; transform: scale(2.5); }}
      100% {{ opacity: 0; transform: scale(2.5); }}
    }}
  </style>

  <!-- Outer card: 16px radius, 1px hairline -->
  <rect x="0.5" y="0.5" width="1079" height="319" rx="15.5" fill="{t['bg']}" stroke="{t['border']}" />

  <!-- Top Stat Strip -->
  <g class="stat s1">
    <text x="24" y="34" class="sans" font-size="12.5" font-weight="400" fill="{t['text_muted']}">Contributions (last 12 months)</text>
    <text x="24" y="68" class="num" font-size="28" font-weight="500" fill="{t['text_primary']}">{stats['total_contributions']:,}</text>
    <text x="92" y="67" class="mono" font-size="12" font-weight="400" fill="{t['accent']}">peak {peak_val}/wk</text>
  </g>

  <g class="stat s2">
    <text x="284" y="34" class="sans" font-size="12.5" font-weight="400" fill="{t['text_muted']}">Commits pushed</text>
    <text x="284" y="68" class="num" font-size="28" font-weight="500" fill="{t['text_primary']}">{stats['total_commits']:,}</text>
    <text x="348" y="67" class="mono" font-size="12" font-weight="400" fill="{t['text_muted']}">{commit_share}% of yearly total</text>
  </g>

  <g class="stat s3">
    <text x="544" y="34" class="sans" font-size="12.5" font-weight="400" fill="{t['text_muted']}">Public repositories</text>
    <text x="544" y="68" class="num" font-size="28" font-weight="500" fill="{t['text_primary']}">{stats['total_repos']}</text>
    <text x="588" y="67" class="mono" font-size="12" font-weight="400" fill="{t['text_muted']}">web, REST APIs &amp; Android</text>
  </g>

  <text x="1056" y="34" text-anchor="end" class="mono" font-size="12" font-weight="400" fill="{t['text_muted']}">Updated {html.escape(stats['updated'])}</text>

  <line x1="24" y1="92" x2="1056" y2="92" stroke="{t['border']}" />

  <!-- Left 2/3: Main Chart -->
  <text x="24" y="120" class="sans" font-size="13.5" font-weight="500" fill="{t['text_primary']}">Weekly activity</text>
  <text x="132" y="120" class="sans" font-size="13" font-weight="400" fill="{t['text_muted']}">Last 16 weeks on GitHub</text>

  <line x1="48" y1="{chart_y0:.0f}" x2="684" y2="{chart_y0:.0f}" stroke="{t['grid']}" stroke-dasharray="3 3" />
  <line x1="48" y1="{(chart_y0 + chart_y1) / 2:.0f}" x2="684" y2="{(chart_y0 + chart_y1) / 2:.0f}" stroke="{t['grid']}" stroke-dasharray="3 3" />
  <line x1="48" y1="{chart_y1:.0f}" x2="684" y2="{chart_y1:.0f}" stroke="{t['border']}" />

  <text x="40" y="{chart_y0 + 4:.0f}" text-anchor="end" class="mono" font-size="11.5" fill="{t['text_muted']}">{y_top_val}</text>
  <text x="40" y="{(chart_y0 + chart_y1) / 2 + 4:.0f}" text-anchor="end" class="mono" font-size="11.5" fill="{t['text_muted']}">{y_mid_val}</text>
  <text x="40" y="{chart_y1 + 4:.0f}" text-anchor="end" class="mono" font-size="11.5" fill="{t['text_muted']}">0</text>

  {"".join(bars_svg)}

  <path class="trend-area" d="{area_d}" fill="url(#areaGrad)" />
  <path class="trend-line" pathLength="1000" d="{line_d}" fill="none" stroke="{t['accent_soft']}" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" />
  <path class="trace-pulse" pathLength="1000" d="{line_d}" fill="none" stroke="{t['accent_trace']}" stroke-width="2.75" stroke-linecap="round" stroke-linejoin="round" />

  <!-- Peak marker & latest endpoint -->
  <g class="callout">
    <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="4" fill="{t['bg']}" stroke="{t['accent_soft']}" stroke-width="2" />
    <rect x="{peak_x - 38:.1f}" y="{tag_y:.1f}" width="76" height="20" rx="5" fill="{t['tag_bg']}" stroke="{t['tag_border']}" />
    <text x="{peak_x:.1f}" y="{tag_y + 13.5:.1f}" text-anchor="middle" class="mono" font-size="11" fill="{t['accent']}">Peak · {peak_val}</text>

    <circle class="live-endpoint" cx="{last_x:.1f}" cy="{last_y:.1f}" r="4.5" fill="{t['accent_soft']}" />
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="3.5" fill="{t['accent_soft']}" />
  </g>

  <text x="{chart_x0:.1f}" y="298" class="mono" font-size="11.5" fill="{t['text_muted']}">{first_lbl}</text>
  <text x="{chart_x0 + (n // 2) * step_x:.1f}" y="298" text-anchor="middle" class="mono" font-size="11.5" fill="{t['text_muted']}">{mid_lbl}</text>
  <text x="{chart_x1:.1f}" y="298" text-anchor="end" class="mono" font-size="11.5" fill="{t['text_muted']}">{last_lbl}</text>

  <line x1="708" y1="108" x2="708" y2="298" stroke="{t['border']}" />

  <!-- Right 1/3: Ranked language breakdown -->
  <text x="732" y="120" class="sans" font-size="13.5" font-weight="500" fill="{t['text_primary']}">Languages</text>
  <text x="812" y="120" class="sans" font-size="13" font-weight="400" fill="{t['text_muted']}">By repository byte share</text>
  {"".join(lang_rows)}
</svg>
"""


def build_toolkit_svg(theme_name: str) -> str:
    t = THEMES[theme_name]

    rows = [
        (
            "Web & frontend",
            "SSR, search, SEO",
            [
                ("typescript", "TypeScript", 118),
                ("javascript", "JavaScript", 114),
                ("react", "React", 86),
                ("nextjs", "Next.js", 94),
            ],
        ),
        (
            "Backend & data",
            "REST, auth, realtime",
            [
                ("python", "Python", 92),
                ("fastapi", "FastAPI", 96),
                ("supabase", "Supabase", 108),
                ("sqlite", "SQLite", 90),
                ("nodejs", "Node.js", 96),
            ],
        ),
        (
            "Android & native",
            "Offline-first apps",
            [
                ("kotlin", "Kotlin", 88),
                ("compose", "Jetpack Compose", 154),
            ],
        ),
    ]

    row_svgs = []
    for r_idx, (group_title, group_meta, items) in enumerate(rows):
        base_y = 20 + r_idx * 52
        delay = 60 + r_idx * 65
        chips = []
        cursor_x = 248
        for icon_key, label, width in items:
            path_d = ICON_PATHS[icon_key]
            chips.append(f"""
      <g transform="translate({cursor_x}, {base_y})">
        <rect x="0" y="0" width="{width}" height="36" rx="8" fill="{t['tag_bg']}" stroke="{t['tag_border']}" />
        <g transform="translate(12, 10) scale(0.6667)">
          <path d="{path_d}" fill="{t['text_secondary']}" />
        </g>
        <text x="36" y="22.5" class="sans" font-size="13" font-weight="500" fill="{t['text_primary']}">{html.escape(label)}</text>
      </g>""")
            cursor_x += width + 12

        divider = (
            f'<line x1="24" y1="{base_y + 44}" x2="1056" y2="{base_y + 44}" stroke="{t["grid"]}" />'
            if r_idx < len(rows) - 1
            else ""
        )

        row_svgs.append(f"""
    <g class="trow" style="animation-delay:{delay}ms">
      <rect class="layer-bar lb{r_idx + 1}" x="14" y="{base_y + 6}" width="2.5" height="24" rx="1.25" fill="{t['accent_soft']}" opacity="0.22" />
      <text x="26" y="{base_y + 16}" class="sans" font-size="13.5" font-weight="500" fill="{t['text_primary']}">{html.escape(group_title)}</text>
      <text x="26" y="{base_y + 33}" class="mono" font-size="11.5" font-weight="400" fill="{t['text_muted']}">{html.escape(group_meta)}</text>
      {"".join(chips)}
    </g>
    {divider}""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 180" width="1080" height="180" role="img" aria-label="Toolkit: TypeScript, JavaScript, React, Next.js, Python, FastAPI, Supabase, SQLite, Node.js, Kotlin, and Jetpack Compose.">
  <title>Engineering toolkit</title>
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
    @media (prefers-reduced-motion: no-preference) {{
      .trow {{
        opacity: 0;
        transform: translateY(6px);
        animation: rowEnter 420ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      .layer-bar {{
        animation: layerCycle 9s cubic-bezier(0.22, 1, 0.36, 1) infinite;
      }}
      .lb1 {{ animation-delay: 0.6s; }}
      .lb2 {{ animation-delay: 3.6s; }}
      .lb3 {{ animation-delay: 6.6s; }}
    }}
    @keyframes rowEnter {{
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes layerCycle {{
      0%, 100% {{ opacity: 0.18; }}
      12%, 26% {{ opacity: 0.95; }}
      38% {{ opacity: 0.18; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="1079" height="179" rx="15.5" fill="{t['bg']}" stroke="{t['border']}" />
  {"".join(row_svgs)}
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    stats = load_stats()

    for mode in ("dark", "light"):
        (ASSETS / f"status-{mode}.svg").write_text(build_status_svg(mode), encoding="utf-8")
        (ASSETS / f"telemetry-{mode}.svg").write_text(build_telemetry_svg(mode, stats), encoding="utf-8")
        (ASSETS / f"toolkit-{mode}.svg").write_text(build_toolkit_svg(mode), encoding="utf-8")

    print(
        f"Generated 6 animated SVGs (contributions={stats['total_contributions']}, "
        f"commits={stats['total_commits']}, repos={stats['total_repos']}, live={stats['live_deployments']})."
    )


if __name__ == "__main__":
    main()
