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
DEFAULT_OUTPUT_PATH = Path("schedule3.html")


def parse_shift_record(item: dict, user_id: str) -> dict | None:
    """Convert one shift record into the internal shift dict format."""
    if item.get("isStagedForDeletion"):
        return None
    shared = item.get("sharedShift")
    if not isinstance(shared, dict):
        return None
    start_raw = shared.get("startDateTime")
    end_raw = shared.get("endDateTime")
    if not start_raw or not end_raw:
        return None
    return {
        "userId": user_id,
        "displayName": str(shared.get("displayName") or ""),
        "notes": str(shared.get("notes") or ""),
        "theme": str(shared.get("theme") or ""),
        "start": datetime.fromisoformat(str(start_raw).replace("Z", "+00:00")),
        "end": datetime.fromisoformat(str(end_raw).replace("Z", "+00:00")),
    }


def parse_shifts_from_full_schedule(
    raw: object,
    allowed_user_ids: set[str],
) -> tuple[list[dict], int]:
    """Parse the nested full_schedule.json schema into shift records."""
    if not isinstance(raw, list):
        raise ValueError("full_schedule.json must be a JSON array of users.")

    shifts: list[dict] = []
    total_records = 0

    for user_entry in raw:
        if not isinstance(user_entry, dict):
            continue

        user_id = user_entry.get("id")
        if not user_id or str(user_id) not in allowed_user_ids:
            continue

        user_shifts = user_entry.get("shifts")
        if not isinstance(user_shifts, list):
            continue

        total_records += len(user_shifts)
        user_id_str = str(user_id)

        for item in user_shifts:
            if not isinstance(item, dict):
                continue
            shift = parse_shift_record(item, user_id_str)
            if shift:
                shifts.append(shift)

    return shifts, total_records


def build_from_files(
    users_path: Path,
    schedule_path: Path,
    output_path: Path,
) -> None:
    users = parse_users(load_json(users_path))
    allowed_user_ids = {user["id"] for user in users}
    shifts, total_records = parse_shifts_from_full_schedule(
        load_json(schedule_path),
        allowed_user_ids,
    )
    html_doc = build_html(users, shifts)
    output_path.write_text(html_doc, encoding="utf-8")
    print(
        f"Wrote {output_path} ({len(shifts)} shifts for {len(users)} users "
        f"from {total_records} total shift records)"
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
