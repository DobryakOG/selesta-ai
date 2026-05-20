"""Парсинг docx-файла «Изменения в расписании»."""

from __future__ import annotations

import io
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from docx import Document
from docx.oxml.ns import qn

from .models import Lesson

_MONTHS = {
    "января": 1, "январь": 1,
    "февраля": 2, "февраль": 2,
    "марта": 3, "март": 3,
    "апреля": 4, "апрель": 4,
    "мая": 5, "май": 5,
    "июня": 6, "июнь": 6,
    "июля": 7, "июль": 7,
    "августа": 8, "август": 8,
    "сентября": 9, "сентябрь": 9,
    "октября": 10, "октябрь": 10,
    "ноября": 11, "ноябрь": 11,
    "декабря": 12, "декабрь": 12,
}

_DATE_RE = re.compile(r"(\d{1,2})[.\s]+(\d{1,2}|[а-яА-Я]+)[.\s]+(\d{2,4})")
_WEEK_RE = re.compile(r"\(([^)]+)\)")


@dataclass(frozen=True)
class DayChanges:
    """Список явных изменений (только заполненные ячейки) для одного дня."""

    day: date
    week_type: str | None  # "числитель" | "знаменатель" | None
    lessons: list[Lesson]


def _parse_date(text: str) -> date | None:
    """Парсит дату из строки вида 'на ПОНЕДЕЛЬНИК 18.05.26г. (числитель)'."""
    match = _DATE_RE.search(text)
    if not match:
        return None
    day_s, month_s, year_s = match.groups()
    try:
        day_n = int(day_s)
    except ValueError:
        return None
    if month_s.isdigit():
        month_n = int(month_s)
    else:
        month_n = _MONTHS.get(month_s.lower())
        if month_n is None:
            return None
    year_n = int(year_s)
    if year_n < 100:
        year_n += 2000
    try:
        return date(year_n, month_n, day_n)
    except ValueError:
        return None


def _parse_week_type(text: str) -> str | None:
    match = _WEEK_RE.search(text)
    if not match:
        return None
    return match.group(1).strip().lower()


def _iter_body_elements(doc: Document) -> Iterable:
    """Итерация по элементам тела документа в их естественном порядке."""
    return doc.element.body.iterchildren()


def _cell_lines(cell) -> list[str]:
    return [part.strip() for part in cell.text.splitlines() if part.strip()]


def _cell_text(cell) -> str:
    return " ".join(_cell_lines(cell))


def _is_header_row(cells: list[str]) -> bool:
    return cells[0] == "" and any(c == "Ауд" for c in cells)


def _split_subject_teacher(lines: list[str]) -> tuple[str, str]:
    if not lines:
        return "", ""
    if len(lines) == 1:
        return lines[0], ""
    return lines[0], " ".join(lines[1:])


def _iter_group_blocks(table, group: str) -> Iterable[tuple[int, list[str], str]]:
    """Перебирает таблицу и возвращает (lesson_num, [subject, teacher...], room)
    для строк, относящихся к указанной группе.
    """
    group_norm = group.strip().lower()
    group_col: int | None = None
    room_col: int | None = None

    for row in table.rows:
        cells_text = [_cell_text(c) for c in row.cells]
        if _is_header_row(cells_text):
            group_col = None
            room_col = None
            for idx, value in enumerate(cells_text):
                if value.lower() == group_norm:
                    group_col = idx
                    room_col = idx + 1 if idx + 1 < len(cells_text) else None
                    break
            continue

        if group_col is None or room_col is None:
            continue

        first = cells_text[0].strip()
        if not first.isdigit():
            continue
        lesson_num = int(first)
        if group_col >= len(row.cells):
            continue
        lines = _cell_lines(row.cells[group_col])
        room = cells_text[room_col] if room_col < len(cells_text) else ""
        if lines:
            yield lesson_num, lines, room.strip()


def parse_changes(docx_bytes: bytes, group: str) -> list[DayChanges]:
    """Парсит .docx и возвращает список явных изменений для указанной группы."""
    doc = Document(io.BytesIO(docx_bytes))

    table_iter = iter(doc.tables)
    paragraph_text: list[str] = []
    days: list[DayChanges] = []

    p_tag = qn("w:p")
    tbl_tag = qn("w:tbl")
    current_date: date | None = None
    current_week: str | None = None

    for elem in _iter_body_elements(doc):
        if elem.tag == p_tag:
            text = "".join(
                t.text or "" for t in elem.iter(qn("w:t"))
            ).strip()
            if not text:
                continue
            paragraph_text.append(text)
            d = _parse_date(text)
            if d is not None:
                current_date = d
                current_week = _parse_week_type(text)
        elif elem.tag == tbl_tag:
            table = next(table_iter, None)
            if table is None or current_date is None:
                continue
            lessons: list[Lesson] = []
            for lesson_num, lines, room in _iter_group_blocks(table, group):
                subject, teacher = _split_subject_teacher(lines)
                lessons.append(
                    Lesson(
                        lesson=lesson_num,
                        subject=subject,
                        teacher=teacher,
                        room=room,
                        source="changes",
                    )
                )
            days.append(
                DayChanges(
                    day=current_date,
                    week_type=current_week,
                    lessons=lessons,
                )
            )

    return days
