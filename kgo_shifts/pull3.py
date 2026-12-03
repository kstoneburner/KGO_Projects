import json
import sys
import time

import requests

URL_Schedule = (
    "https://7ae9177ebf33e019995ed878fb7f9d.08.environment.api.powerplatform.com:443/powerautomate/automations/direct/cu/19/workflows/6bf4b22913994e8980d357c24d48240f/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=MkTtvYzNWMbteVaGzcktRPel5t6D57csomlbhcNEtGY"
)

URL_Schedule = (
    "https://7ae9177ebf33e019995ed878fb7f9d.08.environment.api.powerplatform.com:443/powerautomate/automations/direct/cu/23/workflows/e79a4154d6b240caa19941d0f854449a/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=g-OVYG4COGNvUKfnBsX7cLAN5kexEPfzBSrWinQiksc"
)


URL_Schedule_31_60 = (
    "https://7ae9177ebf33e019995ed878fb7f9d.08.environment.api.powerplatform.com:443/powerautomate/automations/direct/cu/15/workflows/5a355a6a8db44d61942e55746140314d/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=PQDkgEWcarA_qbJsV8BcU2dmgV89G-ZRmERpnibtGso"
)

URL_Schedule_61_90 = (
    "https://7ae9177ebf33e019995ed878fb7f9d.08.environment.api.powerplatform.com:443/powerautomate/automations/direct/cu/12/workflows/6e70a87574dd493c872fe10f5c787bd6/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=Kd7JrjtSNqIwW0D_ge59OWeCoWWH5zTyGx9lJr_eWNc"
)


HEADERS = {"Content-Type": "application/json"}
DATA = {}
POLL_INTERVAL_SEC = 2
MAX_WAIT_SEC = 600
SCHEDULE_PATH = "full_schedule.json"
SAMPLE_SCHEDULE_PATH = "sample_schedule.json"


def get_poll_url(response: requests.Response) -> str | None:
    """Extract the async status URL from a 202 response."""
    location = response.headers.get("Location") or response.headers.get("location")
    if location:
        return location

    if not response.text:
        return None

    try:
        body = response.json()
    except json.JSONDecodeError:
        return None

    # Some Logic Apps / Power Automate versions embed the poll URL in the body.
    try:
        return body["properties"]["trigger"]["outputsLink"]["uri"]
    except (KeyError, TypeError):
        return None


def wait_for_flow_response(initial_response: requests.Response) -> requests.Response:
    """Poll until the flow finishes and returns a final HTTP response."""
    poll_url = get_poll_url(initial_response)
    if not poll_url:
        run_id = initial_response.headers.get("x-ms-workflow-run-id", "unknown")
        raise RuntimeError(
            "Flow returned 202 Accepted but no poll URL was found "
            f"(run id: {run_id}). "
            "Add a Response action to the flow. For long-running flows, enable "
            "'Asynchronous response' on that action so a Location header is returned."
        )

    deadline = time.time() + MAX_WAIT_SEC
    while time.time() < deadline:
        poll_response = requests.get(poll_url, timeout=120)
        if poll_response.status_code != 202:
            return poll_response

        retry_after = poll_response.headers.get("Retry-After")
        sleep_sec = (
            int(retry_after)
            if retry_after and retry_after.isdigit()
            else POLL_INTERVAL_SEC
        )
        time.sleep(sleep_sec)

    raise TimeoutError(f"Timed out after {MAX_WAIT_SEC}s waiting for flow completion.")


def call_flow(url: str) -> requests.Response:
    """POST to a Power Automate flow and wait for the final response."""
    response = requests.post(url, json=DATA, headers=HEADERS, timeout=120)
    print(f"Initial status: {response.status_code}")

    if response.status_code == 202:
        response = wait_for_flow_response(response)

    return response


def response_to_json(response: requests.Response) -> object:
    """Parse the response body as JSON, or return raw text."""
    if not response.text:
        return None
    try:
        return response.json()
    except json.JSONDecodeError:
        return response.text


def extract_shift_records(data: object) -> list:
    """Extract shift records from a flow response payload."""
    if isinstance(data, list):
        return data

    if not isinstance(data, dict):
        return []

    body = data.get("body")
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        value = body.get("value")
        if isinstance(value, list):
            return value

    shifts_wrapper = data.get("shifts")
    if isinstance(shifts_wrapper, dict):
        nested_body = shifts_wrapper.get("body")
        if isinstance(nested_body, dict):
            value = nested_body.get("value")
            if isinstance(value, list):
                return value
        if isinstance(nested_body, list):
            return nested_body

    return []


def load_sample_schedule(path: str) -> dict[str, list]:
    """Load sample_schedule.json or return an empty schedule object."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {"body": []}

    if isinstance(data, dict) and isinstance(data.get("body"), list):
        return data

    return {"body": extract_shift_records(data)}


def save_json_data(path: str, data: object) -> None:
    """Write data to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

    print(f"Saved to {path}")


def shift_id(shift: object) -> str | None:
    """Return the shift record ID, if present."""
    if isinstance(shift, dict) and shift.get("id"):
        return str(shift["id"])
    return None


def merge_shifts(existing: list, incoming: list) -> tuple[list, int, int]:
    """Merge shifts by id. Returns merged list, added count, updated count."""
    body = list(existing)
    index_by_id: dict[str, int] = {}

    for index, shift in enumerate(body):
        record_id = shift_id(shift)
        if record_id:
            index_by_id[record_id] = index

    added = 0
    updated = 0
    for shift in incoming:
        record_id = shift_id(shift)
        if record_id:
            if record_id in index_by_id:
                body[index_by_id[record_id]] = shift
                updated += 1
            else:
                index_by_id[record_id] = len(body)
                body.append(shift)
                added += 1
        else:
            body.append(shift)
            added += 1

    return body, added, updated


def append_shifts_to_sample_schedule(path: str, shifts: list) -> tuple[int, int]:
    """Merge shift records into sample_schedule.json, deduplicating by shift id."""
    schedule = load_sample_schedule(path)
    merged, added, updated = merge_shifts(schedule["body"], shifts)
    schedule["body"] = merged
    save_json_data(path, schedule)
    return added, updated


def save_json(path: str, response: requests.Response) -> None:
    """Write the response body to a JSON file."""
    save_json_data(path, response_to_json(response))


def fetch_and_append_schedule(label: str, url: str) -> int:
    """Fetch a schedule flow and append its shifts to sample_schedule.json."""
    print(f"Fetching schedule {label}...")
    response = call_flow(url)
    if not response.ok:
        print(
            f"Request failed for {label} with status {response.status_code}",
            file=sys.stderr,
        )
        return 1

    shifts = extract_shift_records(response_to_json(response))
    added, updated = append_shifts_to_sample_schedule(SAMPLE_SCHEDULE_PATH, shifts)
    print(
        f"Merged into {SAMPLE_SCHEDULE_PATH}: "
        f"{added} added, {updated} updated by shift id"
    )
    return 0


def main() -> int:
    print("Fetching schedule...")
    schedule_response = call_flow(URL_Schedule)
    if not schedule_response.ok:
        print(f"Request failed with status {schedule_response.status_code}", file=sys.stderr)
        return 1
    save_json(SCHEDULE_PATH, schedule_response)
    return 0

    for label, url in (
        ("31-60", URL_Schedule_31_60),
        ("61-90", URL_Schedule_61_90),
    ):
        if fetch_and_append_schedule(label, url) != 0:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
