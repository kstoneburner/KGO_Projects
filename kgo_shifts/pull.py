import json
import sys
import time

import requests

URL_userIds = (
    "https://7ae9177ebf33e019995ed878fb7f9d.08.environment.api.powerplatform.com:443/"
    "powerautomate/automations/direct/cu/00/workflows/fd7bee93a1ee43e6b5661ea80bf9b587/"
    "triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0"
    "&sig=7YEnyrakcE9VsgWf90E0Sx6_CUuj_5xSUy0tHfgH98Y"
)


URL_Schedule = (
    "https://7ae9177ebf33e019995ed878fb7f9d.08.environment.api.powerplatform.com:443/powerautomate/automations/direct/cu/15/workflows/189d26c03ae4438e965e74ed9777c460/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=YzUVR7IftxOwHSRrAgD9qoIOChHkqbU4KRUesAsCmII"
)

HEADERS = {"Content-Type": "application/json"}
DATA = {}
POLL_INTERVAL_SEC = 2
MAX_WAIT_SEC = 600
SCHEDULE_PATH = "sample_schedule.json"
USERIDS_PATH = "sample_userids.json"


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


def save_json(path: str, response: requests.Response) -> None:
    """Write the response body to a JSON file."""
    if not response.text:
        data = None
    else:
        try:
            data = response.json()
        except json.JSONDecodeError:
            data = response.text

    save_json_data(path, data)


def save_json_data(path: str, data: object) -> None:
    """Write data to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

    print(f"Saved to {path}")


def load_json_file(path: str) -> object | None:
    """Load JSON from disk, or return None if the file does not exist."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def user_ids_from_users_file(data: object | None) -> set[str]:
    """Extract known user IDs from the users JSON file."""
    if not isinstance(data, list):
        return set()

    user_ids: set[str] = set()
    for item in data:
        if isinstance(item, dict) and item.get("id"):
            user_ids.add(str(item["id"]))
    return user_ids


def user_ids_from_schedule(data: object | None) -> set[str]:
    """Extract user IDs referenced by shift records in the schedule JSON."""
    if isinstance(data, dict):
        body = data.get("body", [])
    elif isinstance(data, list):
        body = data
    else:
        return set()

    if not isinstance(body, list):
        return set()

    user_ids: set[str] = set()
    for item in body:
        if not isinstance(item, dict) or item.get("isStagedForDeletion"):
            continue
        user_id = item.get("userId")
        if user_id:
            user_ids.add(str(user_id))
    return user_ids


def find_unknown_schedule_user_ids(schedule_path: str, users_path: str) -> set[str]:
    """Return schedule user IDs that are missing from the local users file."""
    schedule_data = load_json_file(schedule_path)
    known_user_ids = user_ids_from_users_file(load_json_file(users_path))
    schedule_user_ids = user_ids_from_schedule(schedule_data)
    return schedule_user_ids - known_user_ids


def print_response(response: requests.Response) -> None:
    print(f"Status: {response.status_code}")

    run_id = response.headers.get("x-ms-workflow-run-id")
    if run_id:
        print(f"Run ID: {run_id}")

    if response.text:
        try:
            print(json.dumps(response.json(), indent=2))
        except json.JSONDecodeError:
            print(response.text)
    else:
        print("(empty body)")


def main() -> int:
    print("Fetching schedule...")
    schedule_response = call_flow(URL_Schedule)
    print_response(schedule_response)
    if not schedule_response.ok:
        return 1
    save_json(SCHEDULE_PATH, schedule_response)

    print("\nValidating schedule user IDs...")
    unknown_user_ids = find_unknown_schedule_user_ids(SCHEDULE_PATH, USERIDS_PATH)
    if not unknown_user_ids:
        print("All schedule user IDs are present in sample_userids.json.")
        return 0

    print(
        "Unknown user IDs found in schedule "
        f"({len(unknown_user_ids)}): {', '.join(sorted(unknown_user_ids))}"
    )
    print("\nFetching user IDs...")
    userids_response = call_flow(URL_userIds)
    print_response(userids_response)
    if not userids_response.ok:
        return 1
    save_json(USERIDS_PATH, userids_response)

    remaining_unknown = find_unknown_schedule_user_ids(SCHEDULE_PATH, USERIDS_PATH)
    if remaining_unknown:
        print(
            "Warning: schedule still references user IDs missing after refresh: "
            f"{', '.join(sorted(remaining_unknown))}",
            file=sys.stderr,
        )
        return 1

    print("Updated sample_userids.json; all schedule user IDs are now known.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
