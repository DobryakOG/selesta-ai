"""Юнит-тесты парсера docx с изменениями.

Используется реальный файл `Изменения в расписании.docx`,
скачанный с Яндекс.Диска и закоммиченный в репозиторий как фикстура.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from bot.changes_parser import parse_changes

FIXTURE = Path(__file__).parent / "fixtures" / "changes.docx"


@pytest.fixture(scope="module")
def docx_bytes() -> bytes:
    if not FIXTURE.exists():
        pytest.skip(f"Фикстура {FIXTURE} отсутствует — пропускаем интеграционный тест.")
    return FIXTURE.read_bytes()


def test_parses_known_days(docx_bytes: bytes) -> None:
    days = parse_changes(docx_bytes, "П1-25В")
    by_day = {d.day: d for d in days}
    assert date(2026, 5, 18) in by_day
    assert date(2026, 5, 19) in by_day
    assert date(2026, 5, 20) in by_day
    assert date(2026, 5, 21) in by_day


def test_monday_lessons(docx_bytes: bytes) -> None:
    days = parse_changes(docx_bytes, "П1-25В")
    monday = next(d for d in days if d.day == date(2026, 5, 18))
    lessons = {lesson.lesson: lesson for lesson in monday.lessons}
    assert lessons[2].subject.lower().startswith("математика")
    assert lessons[2].teacher == "Борисенкова В.Д."
    assert lessons[2].room == "402"
    assert lessons[4].subject.upper() == "ОБЗР"
    assert lessons[4].room == "305"


def test_week_type_extracted(docx_bytes: bytes) -> None:
    days = parse_changes(docx_bytes, "П1-25В")
    for day in days:
        assert day.week_type is not None
        assert "числитель" in day.week_type


def test_other_group_lookup_does_not_leak(docx_bytes: bytes) -> None:
    # Запрос несуществующей группы — должен вернуть только дни без пар.
    days = parse_changes(docx_bytes, "ABSENT-25Z")
    for day in days:
        assert day.lessons == []
