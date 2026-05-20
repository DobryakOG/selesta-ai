"""Telegram-обработчики команд."""

from __future__ import annotations

import logging
from datetime import date, timedelta

from aiogram import Bot, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message

from .formatter import format_bell_schedule, format_day, format_week
from .schedule_service import ScheduleService

log = logging.getLogger(__name__)


def build_router(service: ScheduleService, admins: frozenset[int]) -> Router:
    router = Router(name="schedule")

    def _is_admin(user_id: int | None) -> bool:
        if not admins:
            return True
        return user_id is not None and user_id in admins

    @router.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        text = (
            "Привет! Я бот расписания группы <b>"
            f"{service.group}</b>.\n\n"
            "Команды:\n"
            "/today — расписание на сегодня\n"
            "/tomorrow — на завтра\n"
            "/week — на ближайшие 7 дней\n"
            "/bells — расписание звонков\n"
            "/chatid — показать ID чата и темы\n"
            "/force_refresh — принудительно перечитать изменения (admin)\n\n"
            "Я слежу за файлом с изменениями на Яндекс.Диске и присылаю обновления в эту тему."
        )
        await message.answer(text, parse_mode=ParseMode.HTML)

    @router.message(Command("help"))
    async def cmd_help(message: Message) -> None:
        await cmd_start(message)

    @router.message(Command("today"))
    async def cmd_today(message: Message) -> None:
        sched = service.schedule_for(date.today())
        await message.answer(
            format_day(sched, service.group),
            parse_mode=ParseMode.HTML,
        )

    @router.message(Command("tomorrow"))
    async def cmd_tomorrow(message: Message) -> None:
        sched = service.schedule_for(date.today() + timedelta(days=1))
        await message.answer(
            format_day(sched, service.group),
            parse_mode=ParseMode.HTML,
        )

    @router.message(Command("week"))
    async def cmd_week(message: Message) -> None:
        today = date.today()
        schedules = [service.schedule_for(today + timedelta(days=i)) for i in range(7)]
        await message.answer(
            format_week(schedules, service.group),
            parse_mode=ParseMode.HTML,
        )

    @router.message(Command("bells"))
    async def cmd_bells(message: Message) -> None:
        await message.answer(
            format_bell_schedule(date.today()),
            parse_mode=ParseMode.HTML,
        )

    @router.message(Command("chatid"))
    async def cmd_chatid(message: Message) -> None:
        chat_id = message.chat.id
        topic_id = message.message_thread_id
        text = (
            f"<b>chat_id:</b> <code>{chat_id}</code>\n"
            f"<b>topic_id:</b> <code>{topic_id if topic_id is not None else '—'}</code>\n\n"
            "Добавьте эти значения в файл <code>.env</code> как "
            "<code>CHAT_ID</code> и <code>SCHEDULE_TOPIC_ID</code>."
        )
        await message.answer(text, parse_mode=ParseMode.HTML)

    @router.message(Command("force_refresh"))
    async def cmd_force(message: Message, bot: Bot) -> None:
        user = message.from_user
        if not _is_admin(user.id if user else None):
            await message.answer("Команда доступна только администраторам.")
            return
        updated = await service.refresh(force=True)
        if updated:
            await message.answer(
                "Файл перечитан. Последнее изменение: "
                f"<code>{service.last_modified}</code>",
                parse_mode=ParseMode.HTML,
            )
        else:
            await message.answer("Не удалось обновить (см. логи).")

    return router
