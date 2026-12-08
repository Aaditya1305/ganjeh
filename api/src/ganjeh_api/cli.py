"""``ganjeh-api``: serve webhooks (uvicorn) or run migrations."""

from __future__ import annotations

import argparse

import uvicorn

from ganjeh_core.config import get_settings
from ganjeh_core.db import migrate
from ganjeh_core.logs import setup_logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="ganjeh-api")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="0.0.0.0")  # noqa: S104 - container entrypoint
    serve.add_argument("--port", type=int, default=8000)
    sub.add_parser("migrate")
    args = parser.parse_args()
    settings = get_settings()
    setup_logging(settings.log_level)
    if args.command == "migrate":
        migrate.upgrade(settings.database_url)
        return
    from ganjeh_api.app import create_app  # noqa: PLC0415

    uvicorn.run(
        create_app(settings),
        host=args.host,
        port=args.port,
        proxy_headers=True,
        access_log=False,  # URLs contain the Bale webhook secret
        log_config=None,
    )


if __name__ == "__main__":
    main()
