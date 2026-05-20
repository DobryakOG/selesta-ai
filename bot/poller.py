"""Фоновая задача: периодический опрос Yandex.Disk и автопуш изменений."""

from __future__ import annotations

import asyncio
import logging
from datetime import date, timedelta

from aiogram import Bot
from aiogram.enums import ParseMode

from .formatter import format_day
from .schedule_service import ScheduleService

log = logging.getLogger(__name__)


async def _send_update(
    bot: Bot,
    service: ScheduleService,
    chat_id: int,
    topic_id: int | None,
) -> None:
    upcoming = [d for d in service.known_change_dates() if d >= date.today()]
    if not upcoming:
        await bot.send_message(
            chat_id=chat_id,
            message_thread_id=topic_id,
            text=(
                "📢 <b>Расписание обновлено</b>\n\n"
                "<i>Изменений для группы "
                f"{service.group} в ближайшие дни не найдено.</i>"
            ),
            parse_mode=ParseMode.HTML,
        )
        return

    header = (
        "📢 <b>Расписание обновлено!</b>\n"
        f"Последнее изменение файла: <code>{service.last_modified}</code>"
    )
    await bot.send_message(
        chat_id=chat_id,
        message_thread_id=topic_id,
        text=header,
        parse_mode=ParseMode.HTML,
    )

    today = date.today()
    horizon = today + timedelta(days=7)
    for d in upcoming:
        if d > horizon:
            break
        schedule = service.schedule_for(d)
        await bot.send_message(
            chat_id=chat_id,
            message_thread_id=topic_id,
            text=format_day(schedule, service.group),
            parse_mode=ParseMode.HTML,
        )


async def poll_loop(
    bot: Bot,
    service: ScheduleService,
    interval: int,
    chat_id: int | None,
    topic_id: int | None,
) -> None:
    """Бесконечный цикл опроса. Запускается как фоновая задача."""
    log.info("Стартует polling Yandex.Disk каждые %d сек.", interval)
    first_run = True
    while True:
        try:
            updated = await service.refresh()
            if updated:
                log.info("Обнаружено обновление файла.")
                if chat_id is not None and not first_run:
                    try:
                        await _send_update(bot, service, chat_id, topic_id)
                    except Exception:
                        log.exception("Не удалось отправить уведомление в чат")
            first_run = False
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Ошибка в polling-цикле")
        await asyncio.sleep(interval)
