"""
Check connectivity to the WinPlus/Prompter automation host from config.ini.

Runs layered checks (same targets as prompt.py validateToken):
  1. TCP to prompt_ip:prompt_port
  2. HTTPS GET base URL
  3. OAuth password grant to /Token (same client_id as prompt.py)

Usage (from repo root):
    python tests/test_prompter_connection.py

Optional overrides:
    python tests/test_prompter_connection.py --config path\\to\\config.ini
"""

from __future__ import annotations

import argparse
import configparser
import socket
import sys
from pathlib import Path

import requests
from oauthlib.oauth2 import LegacyApplicationClient
from requests.packages.urllib3.exceptions import InsecureRequestWarning
from requests_oauthlib import OAuth2Session

CLIENT_ID = "KGO_PROMPT_AUTOMATION"
DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.ini"

requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)


def load_main_config(path: Path) -> dict[str, str | int]:
    if not path.is_file():
        raise FileNotFoundError(f"Config not found: {path}")

    config = configparser.ConfigParser()
    config.read(path)
    if "Main" not in config:
        raise KeyError(f"[Main] section missing in {path}")

    main = config["Main"]
    return {
        "prompt_ip": main["prompt_ip"].strip(),
        "prompt_port": int(main["prompt_port"].strip()),
        "username": main["username"].strip(),
        "password": main["password"].strip(),
    }


def step_tcp(host: str, port: int, timeout: float = 10.0) -> bool:
    print(f"[1/3] TCP {host}:{port} ...")
    try:
        with socket.create_connection((host, port), timeout=timeout):
            print("      OK — port is open.")
            return True
    except OSError as exc:
        print(f"      FAIL — {exc}")
        print("      Check VPN/routing, firewall, and that the prompter is online.")
        return False


def step_https_base(base_url: str, timeout: float = 15.0) -> bool:
    print(f"[2/3] HTTPS GET {base_url} (verify=False) ...")
    try:
        response = requests.get(base_url, verify=False, timeout=timeout)
        print(f"      HTTP {response.status_code} (body length {len(response.content)})")
        # Many WinPlus installs return 404 on /; that still proves TLS + HTTP work.
        if response.status_code >= 500:
            print("      WARN — server error; automation service may be down.")
            return False
        print("      OK — TLS handshake and HTTP response received.")
        return True
    except requests.RequestException as exc:
        print(f"      FAIL — {type(exc).__name__}: {exc}")
        return False


def step_oauth_token(token_url: str, username: str, password: str, timeout: float = 15.0) -> bool:
    print(f"[3/3] OAuth token POST {token_url} ...")
    print(f"      client_id={CLIENT_ID!r}, username={username!r}")
    try:
        oauth = OAuth2Session(client=LegacyApplicationClient(client_id=CLIENT_ID))
        token = oauth.fetch_token(
            token_url=token_url,
            username=username,
            password=password,
            verify=False,
            client_id=CLIENT_ID,
            timeout=timeout,
        )
        access = token.get("access_token")
        if access:
            print(f"      OK — access_token received ({len(access)} chars).")
            print("      (token value not printed)")
            return True
        print("      FAIL — response had no access_token.")
        return False
    except Exception as exc:
        print(f"      FAIL — {type(exc).__name__}: {exc}")
        _diagnose_token_failure(token_url, username, password, timeout)
        return False


def _diagnose_token_failure(
    token_url: str, username: str, password: str, timeout: float
) -> None:
    """Plain POST for status/body hints when oauthlib cannot parse a token."""
    try:
        response = requests.post(
            token_url,
            data={
                "grant_type": "password",
                "username": username,
                "password": password,
                "client_id": CLIENT_ID,
            },
            verify=False,
            timeout=timeout,
        )
        print(f"      Raw POST status: {response.status_code}")
        body = response.text.strip()
        if len(body) > 300:
            body = body[:300] + "..."
        # Avoid echoing tokens if login unexpectedly succeeds on retry.
        if "access_token" in body.lower():
            print("      Raw body: (contains access_token — omitted)")
        else:
            print(f"      Raw body: {body!r}")
    except requests.RequestException as exc:
        print(f"      Raw POST also failed: {exc}")

    print()
    print("Common fixes:")
    print("  • On the prompter: Settings → Automation Interface → START")
    print("  • Confirm username/password in config.ini match Automation Interface")
    print("  • Confirm prompt_ip is the automation API host (not only RossTalk)")
    print("  • If IP changed, update prompt_ip in config.ini")


def main() -> int:
    parser = argparse.ArgumentParser(description="Test Prompter HTTPS/OAuth from config.ini")
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help=f"Path to config.ini (default: {DEFAULT_CONFIG})",
    )
    args = parser.parse_args()

    try:
        cfg = load_main_config(args.config)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1

    host = str(cfg["prompt_ip"])
    port = int(cfg["prompt_port"])
    base_url = f"https://{host}:{port}"
    token_url = f"{base_url}/Token"

    print("Prompter connection test")
    print(f"  config: {args.config.resolve()}")
    print(f"  target: {base_url}")
    print()

    ok_tcp = step_tcp(host, port)
    ok_https = step_https_base(base_url) if ok_tcp else False
    ok_token = (
        step_oauth_token(token_url, str(cfg["username"]), str(cfg["password"]))
        if ok_https
        else False
    )

    print()
    if ok_token:
        print("All checks passed — prompt.py should be able to authenticate.")
        return 0

    if ok_tcp and ok_https:
        print("Network/TLS look fine; fix automation credentials or service on the prompter.")
        return 2

    print("Connectivity problem — resolve network/TLS before debugging OAuth.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
