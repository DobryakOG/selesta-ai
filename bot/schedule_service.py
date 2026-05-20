"""Сервис: совмещает обычное расписание с изменениями из docx."""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from .changes_parser import DayChanges, parse_changes
from .models import DaySchedule, Lesson
from .regular_schedule import load_regular, regular_for_day
from .yandex_disk import YandexDiskClient

log = logging.getLogger(__name__)


@dataclass
class CacheState:
    last_modified: str = ""
    last_sha256: str = ""


class ScheduleService:
    """Хранит данные и предоставляет расписание на нужную дату."""

    def __init__(
        self,
        regular_path: Path,
        state_path: Path,
        yandex: YandexDiskClient,
        group: str,
    ) -> None:
        self._regular_path = regular_path
        self._state_path = state_path
        self._yandex = yandex
        self._group = group
        self._regular = load_regular(regular_path)
        self._changes: dict[date, DayChanges] = {}
        self._state = self._load_state()
        self._lock = asyncio.Lock()

    @property
    def group(self) -> str:
        return self._group

    @property
    def last_modified(self) -> str:
        return self._state.last_modified

    def _load_state(self) -> CacheState:
        if not self._state_path.exists():
            return CacheState()
        try:
            data = json.loads(self._state_path.read_text(encoding="utf-8"))
            return CacheState(
                last_modified=data.get("last_modified", ""),
                last_sha256=data.get("last_sha256", ""),
            )
        except (OSError, json.JSONDecodeError):
            return CacheState()

    def _save_state(self) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(
            json.dumps(
                {
                    "last_modified": self._state.last_modified,
                    "last_sha256": self._state.last_sha256,
                    "saved_at": datetime.now(UTC).isoformat(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    async def refresh(self, *, force: bool = False) -> bool:
        """Скачивает docx если он обновился. Возвращает True, если контент обновился."""
        async with self._lock:
            try:
                meta = await self._yandex.get_metadata()
            except Exception:
                log.exception("Не удалось получить метаданные Yandex.Disk")
                return False

            if (
                not force
                and meta.modified == self._state.last_modified
                and meta.sha256 == self._state.last_sha256
                and self._changes
            ):
                return False

            try:
                content = await self._yandex.download()
            except Exception:
                log.exception("Не удалось скачать файл с Yandex.Disk")
                return False

            try:
                days = parse_changes(content, self._group)
            except Exception:
                log.exception("Не удалось распарсить docx")
                return False

            self._changes = {d.day: d for d in days}
            self._state = CacheState(
                last_modified=meta.modified,
                last_sha256=meta.sha256,
            )
            self._save_state()
            log.info(
                "Обновлено: %d дней изменений (modified=%s)",
                len(days),
                meta.modified,
            )
            return True

    def schedule_for(self, day: date) -> DaySchedule:
        regular_lessons = regular_for_day(self._regular, day)
        change = self._changes.get(day)
        if change is None:
            return DaySchedule(
                day=day,
                lessons=sorted(regular_lessons, key=lambda lesson: lesson.lesson),
                week_type=None,
                has_changes=False,
            )

        by_lesson: dict[int, Lesson] = {lesson.lesson: lesson for lesson in regular_lessons}
        for lesson in change.lessons:
            by_lesson[lesson.lesson] = lesson

        merged = sorted(by_lesson.values(), key=lambda lesson: lesson.lesson)
        return DaySchedule(
            day=day,
            lessons=merged,
            week_type=change.week_type,
            has_changes=bool(change.lessons),
        )

    def known_change_dates(self) -> list[date]:
        return sorted(self._changes.keys())
