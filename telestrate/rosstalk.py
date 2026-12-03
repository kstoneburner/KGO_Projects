import socket


def encode_rosstalk(command: str) -> bytes:
    return command.encode("ascii") + b"\r\n"


def send_rosstalk(
    command: str,
    host: str,
    port: int,
    timeout: float = 5.0,
) -> None:
    payload = encode_rosstalk(command)
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.sendall(payload)
