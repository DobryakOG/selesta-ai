"""Точка входа: запуск Telegram-бота с polling."""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from .config import load_config
from .handlers import build_router
from .poller import poll_loop
from .schedule_service import ScheduleService
from .yandex_disk import YandexDiskClient

log = logging.getLogger(__name__)


async def _amain() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stdout,
    )
    cfg = load_config()
    log.info(
        "Запуск бота. Группа=%s, опрос Yandex.Disk каждые %d сек.",
        cfg.group,
        cfg.poll_interval,
    )

    yandex = YandexDiskClient(cfg.yandex_public_url)
    service = ScheduleService(
        regular_path=cfg.regular_schedule_path,
        state_path=cfg.state_path,
        yandex=yandex,
        group=cfg.group,
    )

    bot = Bot(
        token=cfg.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(build_router(service, cfg.admins))

    poller_task = asyncio.create_task(
        poll_loop(
            bot=bot,
            service=service,
            interval=cfg.poll_interval,
            chat_id=cfg.chat_id,
            topic_id=cfg.schedule_topic_id,
        )
    )

    try:
        await dp.start_polling(bot)
    finally:
        poller_task.cancel()
        try:
            await poller_task
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass
        await bot.session.close()


def main() -> None:
    try:
        asyncio.run(_amain())
    except (KeyboardInterrupt, SystemExit):
        log.info("Остановлено пользователем.")


if __name__ == "__main__":
    main()
