"""PyInstaller entrypoint: run Telestrate (uvicorn) with production defaults."""

from __future__ import annotations

import os
import sys

import uvicorn

import app as telestrate_app


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    log_level = os.environ.get("LOG_LEVEL", "info")

    print(f"Telestrate starting on http://{host}:{port}/", flush=True)
    print(f"Display output: http://127.0.0.1:{port}/display", flush=True)
    print("Press Ctrl+C to stop.", flush=True)

    uvicorn.run(
        telestrate_app.app,
        host=host,
        port=port,
        log_level=log_level,
        access_log=True,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
