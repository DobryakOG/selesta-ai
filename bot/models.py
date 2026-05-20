"""Доменные модели расписания."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Lesson:
    """Одна пара."""

    lesson: int
    subject: str
    teacher: str
    room: str
    source: str  # "regular" | "changes"


@dataclass(frozen=True)
class DaySchedule:
    """Расписание группы на один день."""

    day: date
    lessons: list[Lesson]
    week_type: str | None = None  # "числитель" | "знаменатель" | None
    has_changes: bool = False
