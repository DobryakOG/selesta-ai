"""Загрузка статичного («обычного») расписания из JSON."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .models import Lesson

_WEEKDAY_KEYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


def load_regular(path: Path) -> dict[str, list[Lesson]]:
    """Загружает обычное расписание из JSON и возвращает map weekday_key -> lessons."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    days = raw.get("days", {})
    out: dict[str, list[Lesson]] = {}
    for key, lessons_raw in days.items():
        out[key] = [
            Lesson(
                lesson=int(item["lesson"]),
                subject=str(item["subject"]),
                teacher=str(item.get("teacher", "")),
                room=str(item.get("room", "")),
                source="regular",
            )
            for item in lessons_raw
        ]
    return out


def regular_for_day(regular: dict[str, list[Lesson]], day: date) -> list[Lesson]:
    key = _WEEKDAY_KEYS[day.weekday()]
    return list(regular.get(key, []))
