"""Build a static HTML schedule from user and shift JSON files."""

from __future__ import annotations

import argparse
import html
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("America/Los_Angeles")
PAGE_TITLE = "KGO Director Shifts"

THEME_COLORS: dict[str, str] = {
    "yellow": "#FFF2CC",
    "blue": "#DEEBF7",
    "purple": "#E2DFEA",
    "darkPink": "#F2DCDB",
    "darkPurple": "#CCC0DA",
}
DEFAULT_THEME_COLOR = "#F3F3F3"

WEEKDAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def load_json(path: Path) -> object:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def parse_users(raw: object) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        raise ValueError("Users JSON must be a list.")
    users: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        user_id = item.get("id")
        display_name = item.get("displayName")
        if user_id and display_name:
            users.append({"id": str(user_id), "displayName": str(display_name)})
    return users


def parse_shifts(raw: object) -> list[dict]:
    if isinstance(raw, dict):
        body = raw.get("body", [])
    elif isinstance(raw, list):
        body = raw
    else:
        raise ValueError("Schedule JSON must be an object with 'body' or a list.")

    shifts: list[dict] = []
    for item in body:
        if not isinstance(item, dict):
            continue
        if item.get("isStagedForDeletion"):
            continue
        shared = item.get("sharedShift")
        if not isinstance(shared, dict):
            continue
        user_id = item.get("userId")
        start_raw = shared.get("startDateTime")
        end_raw = shared.get("endDateTime")
        if not user_id or not start_raw or not end_raw:
            continue
        shifts.append(
            {
                "userId": str(user_id),
                "displayName": str(shared.get("displayName") or ""),
                "notes": str(shared.get("notes") or ""),
                "theme": str(shared.get("theme") or ""),
                "start": datetime.fromisoformat(str(start_raw).replace("Z", "+00:00")),
                "end": datetime.fromisoformat(str(end_raw).replace("Z", "+00:00")),
            }
        )
    return shifts


def local_start_date(shift: dict) -> date:
    return shift["start"].astimezone(TIMEZONE).date()


def week_start_saturday(day: date) -> date:
    return day - timedelta(days=(day.weekday() - 5) % 7)


def week_dates(week_start: date) -> list[date]:
    return [week_start + timedelta(days=i) for i in range(7)]


def format_column_header(day: date) -> str:
    return f"{WEEKDAY_NAMES[day.weekday()]}, {day.strftime('%b')} {day.day}"


def format_local_datetime(value: datetime) -> str:
    local = value.astimezone(TIMEZONE)
    hour = local.strftime("%I").lstrip("0") or "12"
    return f"{local.strftime('%a, %b')} {local.day}, {hour}:{local.strftime('%M %p')}"


def format_time_range(start: datetime, end: datetime) -> str:
    return f"{format_local_datetime(start)}\n{format_local_datetime(end)}"


def theme_color(theme: str) -> str:
    return THEME_COLORS.get(theme, DEFAULT_THEME_COLOR)


def notes_lines(notes: str) -> list[str]:
    if not notes.strip():
        return []
    return [line.strip() for line in notes.splitlines() if line.strip()]


def render_shift_content(shift: dict) -> str:
    parts: list[str] = []

    name = html.escape(shift["displayName"])
    if name:
        parts.append(f'<div class="shift-name">{name}</div>')

    for line in notes_lines(shift["notes"]):
        parts.append(f'<div class="shift-notes">{html.escape(line)}</div>')

    time_range = html.escape(format_time_range(shift["start"], shift["end"]))
    parts.append(f'<div class="shift-times">{time_range}</div>')

    return "\n".join(parts)


def render_shift_cell(shift: dict) -> str:
    bg = theme_color(shift["theme"])
    return (
        f'<td class="shift-cell" style="background-color: {bg};">'
        f"{render_shift_content(shift)}</td>"
    )


def render_empty_cell() -> str:
    return '<td class="shift-cell empty"></td>'


def render_legend(themes: set[str]) -> str:
    ordered = sorted(themes, key=str.lower)
    items = []
    for theme in ordered:
        label = html.escape(theme or "unknown")
        color = theme_color(theme)
        items.append(
            f'<span class="legend-item">'
            f'<span class="legend-swatch" style="background-color: {color};"></span>'
            f"{label}</span>"
        )
    if not items:
        return ""
    return (
        '<section class="legend">'
        "<h2>Color Legend</h2>"
        f'<div class="legend-items">{"".join(items)}</div>'
        "</section>"
    )


def build_shift_index(shifts: list[dict]) -> dict[tuple[str, date], list[dict]]:
    index: dict[tuple[str, date], list[dict]] = defaultdict(list)
    for shift in shifts:
        index[(shift["userId"], local_start_date(shift))].append(shift)
    return index


def discover_weeks(shifts: list[dict]) -> list[date]:
    week_starts = {week_start_saturday(local_start_date(shift)) for shift in shifts}
    return sorted(week_starts)


def render_week_table(
    week_start: date,
    users: list[dict[str, str]],
    shift_index: dict[tuple[str, date], list[dict]],
) -> str:
    days = week_dates(week_start)
    header_cells = "".join(f"<th>{html.escape(format_column_header(day))}</th>" for day in days)

    rows: list[str] = []
    for user in users:
        user_name = html.escape(user["displayName"])
        cells: list[str] = []
        for day in days:
            day_shifts = shift_index.get((user["id"], day), [])
            if not day_shifts:
                cells.append(render_empty_cell())
            elif len(day_shifts) == 1:
                cells.append(render_shift_cell(day_shifts[0]))
            else:
                stacked = "".join(
                    f'<div class="shift-stack-item" style="background-color: {theme_color(shift["theme"])};">'
                    f"{render_shift_content(shift)}</div>"
                    for shift in day_shifts
                )
                cells.append(f'<td class="shift-cell multi">{stacked}</td>')
        rows.append(
            f"<tr><th class=\"user-name\">{user_name}</th>{''.join(cells)}</tr>"
        )

    week_label = format_column_header(week_start)
    return (
        f'<section class="week-block">'
        f"<h2>Week of {html.escape(week_label)}</h2>"
        f'<div class="table-wrap"><table>'
        f"<thead><tr><th>Director</th>{header_cells}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        f"</table></div>"
        "</section>"
    )


def build_html(
    users: list[dict[str, str]],
    shifts: list[dict],
    generated_at: datetime | None = None,
) -> str:
    generated_at = generated_at or datetime.now(TIMEZONE)
    shift_index = build_shift_index(shifts)
    weeks = discover_weeks(shifts)
    themes = {shift["theme"] for shift in shifts if shift["theme"]}

    week_sections = "".join(
        render_week_table(week_start, users, shift_index) for week_start in weeks
    )
    legend = render_legend(themes)
    generated_text = html.escape(
        f"{format_local_datetime(generated_at)}, {generated_at.year} {generated_at.tzname()}"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(PAGE_TITLE)}</title>
  <style>
    :root {{
      color-scheme: light;
      font-family: Arial, Helvetica, sans-serif;
      line-height: 1.35;
    }}
    body {{
      margin: 0;
      padding: 1rem;
      background: #fafafa;
      color: #222;
    }}
    h1, h2 {{
      margin: 0 0 0.75rem 0;
    }}
    .legend, .week-block {{
      margin-bottom: 2rem;
      background: #fff;
      border: 1px solid #ddd;
      border-radius: 8px;
      padding: 1rem;
    }}
    .legend-items {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem 1.25rem;
    }}
    .legend-item {{
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      font-size: 0.95rem;
    }}
    .legend-swatch {{
      width: 1rem;
      height: 1rem;
      border: 1px solid #bbb;
      border-radius: 3px;
      display: inline-block;
    }}
    .table-wrap {{
      overflow-x: auto;
    }}
    table {{
      border-collapse: collapse;
      width: max-content;
      min-width: 100%;
    }}
    th, td {{
      border: 1px solid #ccc;
      vertical-align: top;
      padding: 0.5rem;
      min-width: 9rem;
      max-width: 14rem;
    }}
    thead th {{
      background: #efefef;
      text-align: center;
      white-space: nowrap;
    }}
    th.user-name {{
      text-align: left;
      white-space: nowrap;
      background: #efefef;
      min-width: 12rem;
    }}
    td.shift-cell.empty {{
      background: #fff;
    }}
    td.shift-cell.multi {{
      padding: 0;
    }}
    .shift-stack-item {{
      border-bottom: 1px solid #ccc;
      padding: 0.5rem;
    }}
    .shift-stack-item:last-child {{
      border-bottom: none;
    }}
    .shift-name {{
      font-weight: 700;
      margin-bottom: 0.25rem;
    }}
    .shift-notes {{
      font-size: 0.95rem;
      white-space: pre-wrap;
    }}
    .shift-times {{
      margin-top: 0.35rem;
      font-size: 0.8rem;
      color: #555;
      white-space: pre-line;
    }}
    footer {{
      margin-top: 1rem;
      font-size: 0.85rem;
      color: #666;
    }}
  </style>
</head>
<body>
  <h1>{html.escape(PAGE_TITLE)}</h1>
  {legend}
  {week_sections}
  <footer>Generated: {generated_text}</footer>
</body>
</html>
"""


def build_from_files(
    users_path: Path,
    schedule_path: Path,
    output_path: Path,
) -> None:
    users = parse_users(load_json(users_path))
    shifts = parse_shifts(load_json(schedule_path))
    html_doc = build_html(users, shifts)
    output_path.write_text(html_doc, encoding="utf-8")
    print(f"Wrote {output_path} ({len(shifts)} shifts, {len(users)} users)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build schedule HTML from JSON files.")
    parser.add_argument(
        "--users",
        type=Path,
        default=Path("sample_userids.json"),
        help="Path to users JSON (default: sample_userids.json)",
    )
    parser.add_argument(
        "--schedule",
        type=Path,
        default=Path("sample_schedule.json"),
        help="Path to schedule JSON (default: sample_schedule.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("schedule.html"),
        help="Output HTML path (default: schedule.html)",
    )
    args = parser.parse_args(argv)

    try:
        build_from_files(args.users, args.schedule, args.output)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
