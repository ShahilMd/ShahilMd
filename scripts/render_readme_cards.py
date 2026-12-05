#!/usr/bin/env python3
"""Render the animated SVG cards used in ShahilMd's GitHub profile README."""

from __future__ import annotations

import base64
import calendar
import html
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "contributions.json"
OUTPUT_DIR = ROOT / "cards"
CACHE_DIR = ROOT / ".cache" / "profile-fonts"
STATIC = os.environ.get("STATIC", "").strip().lower() in {"1", "true", "yes"}

INK = "#f4f2ed"
MUTED = "#a5a8b0"
CANVAS = "#15181e"
PANEL = "#20242c"
LINE = "#353b46"
CYAN = "#657cff"
BLUE = "#657cff"
RED = "#d9342c"
YELLOW = "#ffc928"
FONT_SOURCES = {
    "serif": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/instrumentserif/InstrumentSerif-Regular.ttf",
        "InstrumentSerif.woff",
    ),
    "sans": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/geist/Geist%5Bwght%5D.ttf",
        "Geist.woff",
    ),
    "mono": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/geistmono/GeistMono%5Bwght%5D.ttf",
        "GeistMono.woff",
    ),
}

REPOSITORIES = [
    {
        "slug": "worksphere",
        "name": "Worksphere",
        "description": "An organizational task platform with integrated real-time collaboration.",
        "language": "TypeScript",
        "label": "COLLABORATION",
    },
    {
        "slug": "leetlab",
        "name": "LeetLab",
        "description": "A hands-on project from my coding and problem-solving journey.",
        "language": "JavaScript",
        "label": "PRACTICE",
    },
    {
        "slug": "spotify-clone",
        "name": "Spotify Clone",
        "description": "A music-streaming interface inspired by Spotify.",
        "language": "TypeScript",
        "label": "INTERFACE",
    },
    {
        "slug": "authentication",
        "name": "Authentication",
        "description": "A TypeScript project exploring authentication flows.",
        "language": "TypeScript",
        "label": "SECURITY",
    },
]

TILES = [
    {
        "file": "build.svg",
        "eyebrow": "BUILD",
        "title": "Make useful things.",
        "detail": "Ideas into working products.",
        "accent": "#3e55e0",
        "text": "#ffffff",
        "muted_text": "#e5eaff",
        "url_label": "PROJECTS",
        "url": "https://github.com/ShahilMd?tab=repositories",
    },
    {
        "file": "connect.svg",
        "eyebrow": "CONNECT",
        "title": "Create together.",
        "detail": "Open to good conversations",
        "accent": RED,
        "text": "#ffffff",
        "muted_text": "#ffe5e2",
        "url_label": "LINKEDIN",
        "url": "https://www.linkedin.com/in/web-dev-md-shahil",
    },
    {
        "file": "learn.svg",
        "eyebrow": "LEARN",
        "title": "Stay curious.",
        "detail": "TypeScript / Next.js / systems",
        "accent": YELLOW,
        "text": "#24231f",
        "muted_text": "#4b4022",
        "url_label": "EXPLORE",
        "url": "https://github.com/ShahilMd?tab=repositories",
    },
]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def get_fonts() -> dict[str, str]:
    """Fetch source fonts once, subset to Latin glyphs, and return WOFF data URIs."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not shutil.which("pyftsubset"):
        raise RuntimeError(
            "Rendering needs font subsetting and Pillow. Install them with: "
            "python -m pip install fonttools brotli pillow"
        )

    fonts: dict[str, str] = {}
    for key, (url, filename) in FONT_SOURCES.items():
        subset_path = CACHE_DIR / filename
        source_path = CACHE_DIR / (filename.removesuffix(".woff") + ".ttf")
        if not source_path.exists():
            request = urllib.request.Request(
                url, headers={"User-Agent": "ShahilMd-Profile-Card-Renderer/1.0"}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                source_path.write_bytes(response.read())

        if not subset_path.exists() or subset_path.stat().st_mtime < source_path.stat().st_mtime:
            subprocess.run(
                [
                    "pyftsubset",
                    str(source_path),
                    f"--output-file={subset_path}",
                    "--flavor=woff",
                    "--unicodes=U+0020-007E",
                    "--layout-features=*",
                    "--name-IDs=*",
                    "--name-languages=*",
                ],
                check=True,
                cwd=ROOT,
            )
        encoded = base64.b64encode(subset_path.read_bytes()).decode("ascii")
        fonts[key] = f"data:font/woff;base64,{encoded}"
    return fonts


def make_ascii_portrait(columns: int = 64, rows: int = 32) -> list[str]:
    avatar_path = ROOT / "assets" / "shahil-avatar.jpg"
    if not avatar_path.exists():
        return []

    ramp = " .:-=+*#%@"
    with Image.open(avatar_path) as source:
        image = source.convert("RGB").resize(
            (columns, rows), Image.Resampling.LANCZOS
        )

    lines: list[str] = []
    for y in range(rows):
        chars: list[str] = []
        for x in range(columns):
            red, green, blue = image.getpixel((x, y))
            # Remove the avatar's red backdrop so the portrait reads cleanly on dark.
            if red > 125 and red > green * 1.5 and green < 95 and blue < 115:
                chars.append(" ")
                continue
            luminance = round(0.2126 * red + 0.7152 * green + 0.0722 * blue)
            # Keep dark details visible; the white glyph density carries the shading.
            ramp_index = 1 + round(luminance / 255 * (len(ramp) - 2))
            chars.append(ramp[ramp_index])
        lines.append("".join(chars))
    return lines


def stylesheet(fonts: dict[str, str], extra: str = "") -> str:
    reduced = """
      @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after { animation: none !important; scroll-behavior: auto !important; }
        .reveal { opacity: 1 !important; transform: none !important; }
        .motion-only { display: none !important; }
      }
    """
    static_override = """
      * { animation: none !important; }
      .reveal { opacity: 1 !important; transform: none !important; animation: none !important; }
      .motion-only { display: none !important; }
    """ if STATIC else ""
    return f"""
      @font-face {{ font-family: 'Instrument Serif'; src: url({fonts['serif']}) format('woff'); font-weight: 400; }}
      @font-face {{ font-family: 'Geist'; src: url({fonts['sans']}) format('woff'); font-weight: 100 900; }}
      @font-face {{ font-family: 'Geist Mono'; src: url({fonts['mono']}) format('woff'); font-weight: 100 900; }}
      * {{ box-sizing: border-box; }}
      .serif {{ font-family: 'Instrument Serif', Georgia, serif; }}
      .sans {{ font-family: 'Geist', Arial, sans-serif; }}
      .mono {{ font-family: 'Geist Mono', 'Courier New', monospace; }}
      .reveal {{ opacity: 0; animation: rise .75s cubic-bezier(.2,.8,.2,1) both; }}
      @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
      @keyframes print {{ from {{ opacity: 0; }} to {{ opacity: .94; }} }}
      @keyframes blink {{ 50% {{ opacity: .35; }} }}
      .cursor {{ animation: blink 1.15s steps(2, start) infinite; }}
      {reduced}
      {static_override}
      {extra}
    """


def document(
    width: int,
    height: int,
    body: str,
    fonts: dict[str, str],
    extra_css: str = "",
) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">'
        f"<style>{stylesheet(fonts, extra_css)}</style>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="22" fill="{CANVAS}" stroke="{LINE}"/>'
        f'<path d="M22 1H{width - 22}" stroke="{CYAN}" stroke-opacity=".7"/>'
        f"{body}</svg>\n"
    )


def save_card(name: str, markup: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / name).write_text(markup, encoding="utf-8")


def motion_tag(tag: str) -> str:
    return "" if STATIC else tag


def render_hero(fonts: dict[str, str]) -> None:
    portrait = "".join(
        f'<text class="reveal ascii-row mono" xml:space="preserve" x="648" y="{40 + row * 6.2:.1f}" '
        f'font-size="5.6" font-weight="600" fill="{INK}" '
        f'style="animation-name:print;animation-duration:.1s;animation-delay:{.08 + row * .01:.3f}s;animation-timing-function:steps(1,end);animation-fill-mode:both">{esc(line)}</text>'
        for row, line in enumerate(make_ascii_portrait())
    )
    body = f"""
      <circle cx="756" cy="135" r="119" fill="{CYAN}" fill-opacity=".025"/>
      <text x="54" y="51" class="mono" font-size="10" letter-spacing="1.7" fill="{MUTED}">
        FULL-STACK DEVELOPER <tspan fill="{CYAN}">/</tspan> KOLKATA, INDIA
      </text>
      <g class="reveal" style="animation-delay:.12s">
        <text x="48" y="132" class="serif" font-size="76" letter-spacing="-1.2" fill="{INK}">
          Md <tspan fill="{CYAN}" font-style="italic">Shahil.</tspan>
        </text>
      </g>
      <g class="reveal" style="animation-delay:.26s">
        <text x="54" y="168" class="sans" font-size="17" fill="{INK}">
          Crafting clean code and scalable solutions.
        </text>
      </g>
      <g class="reveal" style="animation-delay:.38s">
        <text x="54" y="202" class="mono" font-size="10" letter-spacing="1.1" fill="{MUTED}">
          I BUILD FOR THE WEB <tspan fill="{CYAN}">/</tspan> I LEARN BY MAKING
        </text>
      </g>
      {portrait}
      <text x="756" y="258" class="mono" font-size="9" letter-spacing="1.1" text-anchor="middle" fill="{MUTED}">
        ASCII PORTRAIT
      </text>
    """
    save_card("hero.svg", document(880, 286, body, fonts))


def read_contributions() -> list[tuple[date, int]]:
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    result: list[tuple[date, int]] = []
    for item in raw.get("days", []):
        try:
            result.append(
                (date.fromisoformat(item["date"]), max(0, int(item.get("count", 0))))
            )
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(result)


def calendar_months(days: list[tuple[date, int]]) -> list[tuple[date, int]]:
    today = days[-1][0] if days else datetime.now(timezone.utc).date()
    first_month = date(today.year, today.month, 1)
    months: list[date] = []
    for offset in range(11, -1, -1):
        year = first_month.year
        month = first_month.month - offset
        while month <= 0:
            year -= 1
            month += 12
        months.append(date(year, month, 1))
    totals: dict[tuple[int, int], int] = defaultdict(int)
    for day, count in days:
        totals[(day.year, day.month)] += count
    return [(month, totals[(month.year, month.month)]) for month in months]


def streaks(days: list[tuple[date, int]]) -> tuple[int, int, int, int, str]:
    if not days:
        return 0, 0, 0, 0, "n/a"
    active = [day for day, count in days if count > 0]
    active_set = set(active)
    longest = current = 0
    previous: date | None = None
    run = 0
    for day in active:
        run = run + 1 if previous == day - timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day

    today = days[-1][0]
    cursor = today if today in active_set else today - timedelta(days=1)
    while cursor in active_set:
        current += 1
        cursor -= timedelta(days=1)

    busiest_count = max((count for _, count in days), default=0)
    busiest_date = next((day for day, count in reversed(days) if count == busiest_count), None)
    busiest_label = busiest_date.strftime("%A") if busiest_date and busiest_count else "n/a"
    return len(active), current, longest, busiest_count, busiest_label


def render_activity(fonts: dict[str, str], days: list[tuple[date, int]]) -> None:
    months = calendar_months(days)
    active, current_streak, longest_streak, busiest_count, busiest_label = streaks(days)
    total = sum(count for _, count in days)
    chart_left, chart_width = 54, 556
    baseline = 272
    bar_gap = 12
    bar_width = (chart_width - (len(months) - 1) * bar_gap) / len(months)
    max_value = max((value for _, value in months), default=0)
    best_month = max(range(len(months)), key=lambda index: months[index][1]) if max_value else -1
    bars: list[str] = []
    labels: list[str] = []
    for index, (month, value) in enumerate(months):
        x = chart_left + index * (bar_width + bar_gap)
        bar_height = (value / max_value * 112) if max_value else 3
        y = baseline - bar_height
        best = index == best_month
        delay = 2.4 + index * 0.045
        bars.append(
            f'<rect class="bar reveal" style="animation-delay:{delay:.3f}s" '
            f'x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}" '
            f'rx="5" fill="{CYAN if best else INK if value else LINE}"/>'
        )
        if best:
            bars.append(
                f'<text x="{x + bar_width / 2:.1f}" y="{y - 10:.1f}" class="mono" '
                f'font-size="10" text-anchor="middle" fill="{CYAN}">{value:,}</text>'
            )
        labels.append(
            f'<text x="{x + bar_width / 2:.1f}" y="294" text-anchor="middle" '
            f'class="mono" font-size="9" fill="{MUTED}">{calendar.month_abbr[month.month].upper()}</text>'
        )
    current_value = f"{current_streak} days" if days else "n/a"
    longest_value = f"{longest_streak} days longest" if days else "Longest streak n/a"
    active_value = f"{active} / {len(days)}" if days else "n/a"
    busiest_value = f"{busiest_count}" if days else "n/a"
    body = f"""
      <text x="48" y="48" class="mono" font-size="10" letter-spacing="1.4" fill="{MUTED}">THE LAST 12 MONTHS ON GITHUB</text>
      <text x="50" y="105" class="serif" font-size="48" fill="{INK}">
        {f"{total:,}" if days else "n/a"} <tspan font-style="italic">contributions</tspan>
      </text>
      <text x="832" y="48" class="mono" font-size="9" text-anchor="end" fill="{MUTED}">{("UPDATED DAILY" if days else "AWAITING FIRST SYNC")}</text>
      <path d="M54 {baseline}H610" stroke="{LINE}" stroke-width="1"/>
      {''.join(bars)}
      {''.join(labels)}
      <text x="663" y="102" class="serif" font-size="38" fill="{INK}">{esc(current_value)}</text>
      <text x="665" y="124" class="sans" font-size="11" fill="{MUTED}">current streak</text>
      <text x="665" y="145" class="sans" font-size="11" fill="{MUTED}">{esc(longest_value)}</text>
      <path d="M660 160H832" stroke="{LINE}" stroke-width="1"/>
      <text x="663" y="204" class="serif" font-size="34" fill="{INK}">{esc(active_value)}</text>
      <text x="665" y="226" class="sans" font-size="11" fill="{MUTED}">days with a contribution</text>
      <path d="M660 242H832" stroke="{LINE}" stroke-width="1"/>
      <text x="663" y="282" class="serif" font-size="36" fill="{INK}">{esc(busiest_value)}</text>
      <text x="665" y="305" class="sans" font-size="11" fill="{MUTED}">{esc(busiest_label)} / busiest day</text>
    """
    save_card("activity.svg", document(880, 326, body, fonts))


def render_tile(fonts: dict[str, str], tile: dict[str, str], index: int) -> None:
    accent = tile["accent"]
    text_color = tile["text"]
    muted_text = tile["muted_text"]
    body = f"""
      <rect x="1" y="1" width="284" height="208" rx="19" fill="{accent}"/>
      <text x="22" y="38" class="mono" font-size="10" letter-spacing="1.3" fill="{text_color}">{esc(tile['eyebrow'])}</text>
      <text x="254" y="38" class="sans" font-size="16" text-anchor="middle" fill="{text_color}">-&gt;</text>
      <g class="reveal" style="animation-delay:{3.75 + index * .16:.2f}s">
        <text x="22" y="109" class="serif" font-size="26" font-style="italic" fill="{text_color}">{esc(tile['title'])}</text>
        <text x="22" y="145" class="sans" font-size="11" fill="{muted_text}">{esc(tile['detail'])}</text>
      </g>
      <path d="M22 179H264" stroke="{text_color}" stroke-opacity=".28"/>
      <text x="22" y="198" class="mono" font-size="9" letter-spacing=".8" fill="{text_color}">{esc(tile['url_label'])} <tspan class="arrow">-&gt;</tspan></text>
      {motion_tag(f'<circle class="motion-only" cx="254" cy="33" r="14" fill="none" stroke="{text_color}" stroke-opacity=".7"><animate attributeName="r" values="14;22;14" dur="3.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".65;0;.65" dur="3.2s" repeatCount="indefinite"/></circle>')}
    """
    extra = ".arrow { transition: transform .3s ease; }"
    save_card(tile["file"], document(286, 210, body, fonts, extra))


def render_repo(fonts: dict[str, str], repo: dict[str, str], index: int) -> None:
    accent = [CYAN, RED, BLUE, YELLOW][index % 4]
    body = f"""
      <rect x="1" y="1" width="878" height="148" rx="21" fill="{PANEL}" stroke="{LINE}"/>
      <text x="34" y="38" class="mono" font-size="10" letter-spacing="1.6" fill="{accent}">FEATURED / {index + 1:02d}</text>
      <g class="reveal" style="animation-delay:{4.9 + index * .18:.2f}s">
        <text x="32" y="81" class="serif" font-size="34" fill="{INK}">{esc(repo['name'])}</text>
        <text x="34" y="108" class="sans" font-size="13" fill="{MUTED}">{esc(repo['description'])}</text>
      </g>
      <rect x="34" y="121" width="96" height="19" rx="9.5" fill="{CANVAS}" stroke="{LINE}"/>
      <circle cx="47" cy="130.5" r="3" fill="{accent}"/>
      <text x="57" y="134" class="mono" font-size="9" fill="{INK}">{esc(repo['language'])}</text>
      <text x="830" y="83" class="sans" font-size="24" text-anchor="end" fill="{accent}">-&gt;</text>
      <path d="M730 52h100" stroke="{accent}" stroke-opacity=".18"/>
      {motion_tag(f'<path class="motion-only" d="M732 52h38" stroke="{accent}" stroke-width="2" stroke-linecap="round"><animate attributeName="stroke-dasharray" values="0 100;38 62;0 100" dur="3.8s" repeatCount="indefinite"/></path>')}
    """
    save_card(f"repo-{repo['slug']}.svg", document(880, 151, body, fonts))


def contribution_level(count: int, maximum: int) -> tuple[str, float]:
    if count <= 0:
        return "#292e37", 1
    ratio = count / max(1, maximum)
    if ratio < 0.25:
        return "#303b72", 1
    if ratio < 0.5:
        return "#3e51ad", 1
    if ratio < 0.75:
        return "#5368d4", 1
    return CYAN, 1


def render_contributions(fonts: dict[str, str], days: list[tuple[date, int]]) -> None:
    if days:
        usable = days[-371:]
    else:
        today = datetime.now(timezone.utc).date()
        usable = [(today - timedelta(days=364 - index), 0) for index in range(365)]
    graph_x, graph_y = 53, 82
    cell, gap = 10, 4
    max_count = max((count for _, count in usable), default=0)
    first = usable[0][0]
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday.
    cells: list[str] = []
    months_seen: set[tuple[int, int]] = set()
    month_labels: list[str] = []
    max_columns = 53
    for index, (day, count) in enumerate(usable):
        position = index + offset
        col, row = position // 7, position % 7
        if col >= max_columns:
            continue
        color, opacity = contribution_level(count, max_count)
        delay = min(2.7, 1.15 + position * .0011)
        cells.append(
            f'<rect class="reveal" style="animation-delay:{delay:.3f}s" '
            f'x="{graph_x + col * (cell + gap)}" y="{graph_y + row * (cell + gap)}" '
            f'width="{cell}" height="{cell}" rx="2" fill="{color}" fill-opacity="{opacity}">'
            f'<title>{day.isoformat()}: {count} contributions</title></rect>'
        )
        month_key = (day.year, day.month)
        if day.day <= 7 and month_key not in months_seen:
            months_seen.add(month_key)
            if index != 0 or day.day == 1:
                month_labels.append(
                    f'<text x="{graph_x + col * (cell + gap)}" y="68" class="mono" font-size="9" fill="{MUTED}">{calendar.month_abbr[day.month].upper()}</text>'
                )
    legend = []
    legend_x = 696
    for index, color in enumerate(("#292e37", "#303b72", "#3e51ad", "#5368d4", CYAN)):
        legend.append(
            f'<rect x="{legend_x + index * 17}" y="209" width="10" height="10" rx="2" fill="{color}"/>'
        )
    total = sum(count for _, count in days)
    body = f"""
      <text x="49" y="47" class="serif" font-size="29" fill="{INK}">
        Every day, <tspan fill="{CYAN}" font-style="italic">in blue.</tspan>
      </text>
      <text x="830" y="44" class="mono" font-size="10" text-anchor="end" fill="{MUTED}">{f"{total:,} CONTRIBUTIONS / YEAR" if days else "AWAITING FIRST SYNC"}</text>
      {''.join(month_labels)}
      {''.join(cells)}
      <text x="54" y="219" class="mono" font-size="9" fill="{MUTED}">LESS</text>
      {''.join(legend)}
      <text x="790" y="219" class="mono" font-size="9" fill="{MUTED}">MORE</text>
      <text x="54" y="246" class="sans" font-size="10" fill="{MUTED}">
        {("Live contribution data appears after the first scheduled refresh." if not days else "Small steps, steady progress.")}
      </text>
    """
    save_card("contributions.svg", document(880, 264, body, fonts))


def main() -> int:
    try:
        fonts = get_fonts()
        days = read_contributions()
        render_hero(fonts)
        render_activity(fonts, days)
        for index, tile in enumerate(TILES):
            render_tile(fonts, tile, index)
        for index, repo in enumerate(REPOSITORIES):
            render_repo(fonts, repo, index)
        render_contributions(fonts, days)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Card rendering failed: {error}", file=sys.stderr)
        return 1
    print(f"Rendered 10 SVG cards in {OUTPUT_DIR.relative_to(ROOT)} ({'static' if STATIC else 'animated'}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
