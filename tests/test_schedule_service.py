"""Тесты слияния обычного расписания с изменениями."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from bot.changes_parser import DayChanges, parse_changes
from bot.models import Lesson
from bot.regular_schedule import load_regular
from bot.schedule_service import ScheduleService

REGULAR_PATH = Path(__file__).parent.parent / "data" / "regular_p1_25v.json"
FIXTURE = Path(__file__).parent / "fixtures" / "changes.docx"


def _make_service(changes: dict[date, DayChanges]) -> ScheduleService:
    """Создаёт сервис без обращения к Yandex.Disk (для unit-тестов)."""
    svc = ScheduleService.__new__(ScheduleService)
    svc._regular = load_regular(REGULAR_PATH)
    svc._changes = changes
    return svc


def test_regular_only_day() -> None:
    svc = _make_service({})
    # Понедельник без изменений → обычное расписание из JSON.
    sched = svc.schedule_for(date(2026, 5, 25))  # понедельник
    assert sched.has_changes is False
    assert [lesson.lesson for lesson in sched.lessons] == [1, 2, 3, 4]
    assert all(lesson.source == "regular" for lesson in sched.lessons)


def test_change_overrides_regular() -> None:
    forced = DayChanges(
        day=date(2026, 5, 25),
        week_type="числитель",
        lessons=[
            Lesson(lesson=2, subject="FAKE", teacher="X", room="999", source="changes"),
        ],
    )
    svc = _make_service({forced.day: forced})
    sched = svc.schedule_for(forced.day)
    assert sched.has_changes is True
    by_lesson = {lesson.lesson: lesson for lesson in sched.lessons}
    assert by_lesson[2].subject == "FAKE"
    assert by_lesson[2].source == "changes"
    # Остальные пары остались из обычного.
    assert by_lesson[1].source == "regular"
    assert by_lesson[3].source == "regular"


def test_sunday_empty() -> None:
    svc = _make_service({})
    sched = svc.schedule_for(date(2026, 5, 24))
    assert sched.lessons == []


def test_integration_real_changes() -> None:
    if not FIXTURE.exists():
        pytest.skip("Нет фикстуры changes.docx")
    days = parse_changes(FIXTURE.read_bytes(), "П1-25В")
    svc = _make_service({d.day: d for d in days})
    monday = svc.schedule_for(date(2026, 5, 18))
    assert monday.has_changes is True
    by_lesson = {lesson.lesson: lesson for lesson in monday.lessons}
    # Из изменений: 4-я пара ОБЗР.
    assert by_lesson[4].subject.upper() == "ОБЗР"
    assert by_lesson[4].source == "changes"
    # Из обычного расписания: 1-я пара осталась.
    assert by_lesson[1].source == "regular"
