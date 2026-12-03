"""
Send a RossTalk-style command to the local prompt.py TCP listener.

Usage:
    python send_rosstalk.py GET_ALL_COMMANDS
    python send_rosstalk.py prompt

Run prompt.py first so it is listening on the configured RossTalk port (default 7788).
"""

import argparse
import socket
import sys

HOST = "10.100.204.25"
PORT = 7788
# prompt.py strips a trailing CRLF after decode("utf-8")
ROSTSTALK_TERMINATOR = "\r\n"
RECV_TIMEOUT_SEC = 30


def send_message(message: str, host: str = HOST, port: int = PORT) -> None:
    payload = (message + ROSTSTALK_TERMINATOR).encode("utf-8")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(RECV_TIMEOUT_SEC)
        print(f"Connecting to {host}:{port} ...")
        sock.connect((host, port))
        sock.sendall(payload)
        print(f"Sent ({len(payload)} bytes): {message!r} + CRLF")

        try:
            reply = sock.recv(4096)
            if reply:
                print(f"Reply ({len(reply)} bytes): {reply.decode('utf-8', errors='replace')!r}")
            else:
                print("Connection closed by server (no reply body).")
        except socket.timeout:
            print(
                "No reply within timeout (listener may still be processing OAuth/API in prompt.py)."
            )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Send a RossTalk message to prompt.py on 127.0.0.1:7788."
    )
    parser.add_argument(
        "message",
        help="Command string (e.g. GET_ALL_COMMANDS, prompt, or a passthru command name)",
    )
    args = parser.parse_args()

    message = args.message.strip()
    if not message:
        print("Message must not be empty.", file=sys.stderr)
        return 1

    try:
        send_message(message)
    except ConnectionRefusedError:
        print(
            f"Connection refused on {HOST}:{PORT}. Is prompt.py running and listening?",
            file=sys.stderr,
        )
        return 1
    except OSError as exc:
        print(f"Socket error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
