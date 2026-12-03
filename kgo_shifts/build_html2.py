"""Build schedule HTML from full_schedule.json for users in sample_userids.json."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from build_html import build_html, load_json, parse_users

DEFAULT_USERS_PATH = Path("sample_userids.json")
DEFAULT_SCHEDULE_PATH = Path("full_schedule.json")
DEFAULT_OUTPUT_PATH = Path("schedule2.html")


def extract_shift_records(raw: object) -> list:
    """Return the shift record list from full_schedule.json or similar payloads."""
    if not isinstance(raw, dict):
        raise ValueError("Schedule JSON must be a JSON object.")

    shifts_wrapper = raw.get("shifts")
    if isinstance(shifts_wrapper, dict):
        body = shifts_wrapper.get("body")
        if isinstance(body, dict):
            value = body.get("value")
            if isinstance(value, list):
                return value
        if isinstance(body, list):
            return body

    body = raw.get("body")
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        value = body.get("value")
        if isinstance(value, list):
            return value

    raise ValueError("Could not find shift records in schedule JSON.")


def parse_shifts(body: list, allowed_user_ids: set[str]) -> list[dict]:
    """Parse shift records and keep only users listed in sample_userids.json."""
    shifts: list[dict] = []
    for item in body:
        if not isinstance(item, dict):
            continue
        if item.get("isStagedForDeletion"):
            continue
        user_id = item.get("userId")
        if not user_id or str(user_id) not in allowed_user_ids:
            continue
        shared = item.get("sharedShift")
        if not isinstance(shared, dict):
            continue
        start_raw = shared.get("startDateTime")
        end_raw = shared.get("endDateTime")
        if not start_raw or not end_raw:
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


def build_from_files(
    users_path: Path,
    schedule_path: Path,
    output_path: Path,
) -> None:
    users = parse_users(load_json(users_path))
    allowed_user_ids = {user["id"] for user in users}
    body = extract_shift_records(load_json(schedule_path))
    shifts = parse_shifts(body, allowed_user_ids)
    html_doc = build_html(users, shifts)
    output_path.write_text(html_doc, encoding="utf-8")
    print(
        f"Wrote {output_path} ({len(shifts)} shifts for {len(users)} users "
        f"from {len(body)} total shift records)"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build schedule HTML from full_schedule.json filtered by user IDs."
    )
    parser.add_argument(
        "--users",
        type=Path,
        default=DEFAULT_USERS_PATH,
        help=f"Path to users JSON (default: {DEFAULT_USERS_PATH})",
    )
    parser.add_argument(
        "--schedule",
        type=Path,
        default=DEFAULT_SCHEDULE_PATH,
        help=f"Path to schedule JSON (default: {DEFAULT_SCHEDULE_PATH})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help=f"Output HTML path (default: {DEFAULT_OUTPUT_PATH})",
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
