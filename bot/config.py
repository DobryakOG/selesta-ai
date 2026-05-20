"""Конфигурация бота из переменных окружения."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Config:
    bot_token: str
    chat_id: int | None
    schedule_topic_id: int | None
    group: str
    yandex_public_url: str
    poll_interval: int
    admins: frozenset[int]

    @property
    def regular_schedule_path(self) -> Path:
        return DATA_DIR / "regular_p1_25v.json"

    @property
    def state_path(self) -> Path:
        return DATA_DIR / "state.json"


def _int_or_none(value: str | None) -> int | None:
    if value is None or value.strip() == "":
        return None
    return int(value)


def _parse_admins(value: str | None) -> frozenset[int]:
    if not value:
        return frozenset()
    return frozenset(int(item.strip()) for item in value.split(",") if item.strip())


def load_config() -> Config:
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN не задан. Скопируйте .env.example в .env и заполните.")

    return Config(
        bot_token=token,
        chat_id=_int_or_none(os.environ.get("CHAT_ID")),
        schedule_topic_id=_int_or_none(os.environ.get("SCHEDULE_TOPIC_ID")),
        group=os.environ.get("GROUP", "П1-25В").strip(),
        yandex_public_url=os.environ.get(
            "YANDEX_PUBLIC_URL",
            "https://disk.yandex.ru/i/UUDjV0qRY5HPRg",
        ).strip(),
        poll_interval=int(os.environ.get("POLL_INTERVAL", "300")),
        admins=_parse_admins(os.environ.get("ADMINS")),
    )
