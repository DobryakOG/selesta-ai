"""Форматирование расписания в HTML-сообщение Telegram."""

from __future__ import annotations

from datetime import date

from .bell_schedule import bell_for, bells_for
from .models import DaySchedule, Lesson

_WEEKDAY_NAMES = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
]


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _format_time(value) -> str:
    return value.strftime("%H:%M")


def _format_lesson(day: date, lesson: Lesson) -> str:
    bell = bell_for(day, lesson.lesson)
    if bell is None:
        time_part = f"<b>{lesson.lesson}.</b>"
    else:
        time_part = (
            f"<b>{lesson.lesson}.</b> "
            f"<code>{_format_time(bell.start)}–{_format_time(bell.end)}</code>"
        )
    badge = " ⚠️" if lesson.source == "changes" else ""
    teacher = f" · {_esc(lesson.teacher)}" if lesson.teacher else ""
    room = f" · <i>каб. {_esc(lesson.room)}</i>" if lesson.room else ""
    return f"{time_part}{badge} {_esc(lesson.subject)}{teacher}{room}"


def format_day(schedule: DaySchedule, group: str) -> str:
    weekday_name = _WEEKDAY_NAMES[schedule.day.weekday()]
    header = (
        f"📅 <b>{weekday_name}, {schedule.day.strftime('%d.%m.%Y')}</b> · {_esc(group)}"
    )
    week_line = (
        f"\n<i>{_esc(schedule.week_type)}</i>" if schedule.week_type else ""
    )

    if not schedule.lessons:
        body = "\n\n<i>В этот день пар нет.</i>"
        return header + week_line + body

    first = schedule.lessons[0]
    last = schedule.lessons[-1]
    first_bell = bell_for(schedule.day, first.lesson)
    last_bell = bell_for(schedule.day, last.lesson)
    summary_parts: list[str] = []
    if first_bell:
        summary_parts.append(f"начало в <b>{_format_time(first_bell.start)}</b>")
    if last_bell:
        summary_parts.append(f"конец в <b>{_format_time(last_bell.end)}</b>")
    summary_parts.append(f"пар: <b>{len(schedule.lessons)}</b>")
    summary = "\n" + " · ".join(summary_parts)

    lines = [_format_lesson(schedule.day, lesson) for lesson in schedule.lessons]
    body = "\n\n" + "\n".join(lines)

    changes_note = ""
    if schedule.has_changes:
        changes_note = "\n\n⚠️ <i>Есть изменения относительно обычного расписания.</i>"

    return header + week_line + summary + body + changes_note


def format_week(schedules: list[DaySchedule], group: str) -> str:
    chunks = [format_day(s, group) for s in schedules]
    return "\n\n— — — — —\n\n".join(chunks)


def format_bell_schedule(day: date) -> str:
    bells = bells_for(day)
    weekday_name = _WEEKDAY_NAMES[day.weekday()]
    lines = [f"🔔 <b>Звонки на {weekday_name.lower()}</b>"]
    for bell in bells:
        lines.append(
            f"<b>{bell.lesson}.</b> <code>"
            f"{_format_time(bell.start)}–{_format_time(bell.end)}</code>"
        )
    return "\n".join(lines)
