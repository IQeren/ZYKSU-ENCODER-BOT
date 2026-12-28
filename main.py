import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import logging
from aiohttp import web
from telegram.ext import Application

from config import (
    ENCODE_BOT_TOKEN, ADMIN_BOT_TOKEN,
    VERIFY_BOT_TOKEN, PERSONAL_BOT_TOKEN
)
from bots import encode_bot, admin_bot, verify_bot, personal_bot

logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("zyksu")

PORT = int(os.getenv("PORT", "8080"))


async def run_bot(name, token, build_fn):
    app = Application.builder().token(token).build()
    build_fn(app)
    log.info(f"starting {name}")
    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    return app


async def health(request):
    return web.Response(text="ok")


async def main():
    apps = []
    apps.append(await run_bot("encode", ENCODE_BOT_TOKEN, encode_bot.register))
    apps.append(await run_bot("admin", ADMIN_BOT_TOKEN, admin_bot.register))
    apps.append(await run_bot("verify", VERIFY_BOT_TOKEN, verify_bot.register))
    apps.append(await run_bot("personal", PERSONAL_BOT_TOKEN, personal_bot.register))
    log.info("all 4 bots running")

    server = web.Application()
    server.router.add_get("/", health)
    server.router.add_get("/health", health)
    runner = web.AppRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    log.info(f"health server on port {PORT}")

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        for a in apps:
            await a.updater.stop()
            await a.stop()
            await a.shutdown()


if __name__ == "__main__":
    asyncio.run(main())