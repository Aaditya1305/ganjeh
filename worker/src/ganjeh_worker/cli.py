"""``ganjeh-worker``: run the worker and operational commands."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import signal
from pathlib import Path

from ganjeh_core.config import get_settings
from ganjeh_core.crypto import encode_key, generate_key
from ganjeh_core.db import migrate
from ganjeh_core.db.session import transaction
from ganjeh_core.logs import setup_logging
from ganjeh_core.processing.telegram_export import parse_export
from ganjeh_worker.context import WorkerContext
from ganjeh_worker.pipeline import import_messages
from ganjeh_worker.runner import run


async def _run(concurrency: int) -> None:
    w = WorkerContext.from_settings(get_settings())
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop.set)
    try:
        await run(w, stop, concurrency)
    finally:
        await w.aclose()


async def _reindex() -> None:
    from sqlalchemy import select  # noqa: PLC0415

    from ganjeh_core.db.models import User  # noqa: PLC0415

    w = WorkerContext.from_settings(get_settings())
    async with w.sessions() as session:
        user_ids = list(await session.scalars(select(User.id)))
    for user_id in user_ids:
        async with transaction(w.sessions) as session:
            user = await w.store.user_by_id(session, user_id)
            if user is not None:
                chunks = await w.search.reindex_user(session, user)
                print(f"user {user_id}: {chunks} chunks")
    await w.aclose()


async def _import(data: bytes, platform: str, platform_user_id: int) -> None:
    w = WorkerContext.from_settings(get_settings())
    messages = list(parse_export(data))
    async with transaction(w.sessions) as session:
        user = await w.store.get_or_create_user(
            session, platform, platform_user_id, platform_user_id
        )
    items, links, txs = await import_messages(w, user, messages, "import")
    print(f"imported {items} items ({links} links queued, {txs} transactions)")
    await w.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(prog="ganjeh-worker")
    sub = parser.add_subparsers(dest="command", required=True)
    run_cmd = sub.add_parser("run", help="process jobs and deliver reminders")
    run_cmd.add_argument("--concurrency", type=int, default=4)
    sub.add_parser("migrate", help="apply database migrations")
    sub.add_parser("keygen", help="print a new GANJEH_MASTER_KEY")
    sub.add_parser("reindex", help="rebuild search index (after changing embedding model)")
    imp = sub.add_parser("import-telegram", help="import a large Telegram JSON export")
    imp.add_argument("file", type=Path)
    imp.add_argument("--platform", choices=["telegram", "bale"], default="telegram")
    imp.add_argument("--user-id", type=int, required=True, help="your numeric user id")
    args = parser.parse_args()

    if args.command == "keygen":
        print(encode_key(generate_key()))
        return
    settings = get_settings()
    setup_logging(settings.log_level)
    if args.command == "migrate":
        migrate.upgrade(settings.database_url)
    elif args.command == "run":
        asyncio.run(_run(args.concurrency))
    elif args.command == "reindex":
        asyncio.run(_reindex())
    elif args.command == "import-telegram":
        asyncio.run(_import(args.file.read_bytes(), args.platform, args.user_id))


if __name__ == "__main__":
    main()
