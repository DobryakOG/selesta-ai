"""Расписание звонков (время пар) — статичные данные из фото."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time


@dataclass(frozen=True)
class Bell:
    lesson: int
    start: time
    end: time


# I, II пары одинаковые во все дни.
# С III пары: понедельник отличается из-за 30-минутной церемонии поднятия флага / классного часа.
_MONDAY = [
    Bell(1, time(8, 30), time(10, 0)),
    Bell(2, time(10, 15), time(11, 45)),
    Bell(3, time(12, 15), time(13, 45)),
    Bell(4, time(14, 0), time(15, 30)),
    Bell(5, time(15, 45), time(17, 15)),
    Bell(6, time(17, 30), time(19, 0)),
]

_OTHER = [
    Bell(1, time(8, 30), time(10, 0)),
    Bell(2, time(10, 15), time(11, 45)),
    Bell(3, time(12, 5), time(13, 35)),
    Bell(4, time(13, 50), time(15, 20)),
    Bell(5, time(15, 35), time(17, 5)),
    Bell(6, time(17, 20), time(18, 50)),
]


def bells_for(day: date) -> list[Bell]:
    """Вернёт расписание звонков на указанный день."""
    return _MONDAY if day.weekday() == 0 else _OTHER


def bell_for(day: date, lesson: int) -> Bell | None:
    for bell in bells_for(day):
        if bell.lesson == lesson:
            return bell
    return None
