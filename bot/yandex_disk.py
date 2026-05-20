"""Клиент Yandex.Disk public API для скачивания публичного файла."""

from __future__ import annotations

from dataclasses import dataclass

import aiohttp

_RESOURCES_URL = "https://cloud-api.yandex.net/v1/disk/public/resources"
_DOWNLOAD_URL = "https://cloud-api.yandex.net/v1/disk/public/resources/download"


@dataclass(frozen=True)
class PublicResource:
    name: str
    modified: str  # ISO datetime
    md5: str
    sha256: str
    size: int


class YandexDiskClient:
    def __init__(self, public_url: str, timeout: float = 30.0) -> None:
        self._public_url = public_url
        self._timeout = aiohttp.ClientTimeout(total=timeout)

    async def get_metadata(self) -> PublicResource:
        async with aiohttp.ClientSession(timeout=self._timeout) as session:
            async with session.get(
                _RESOURCES_URL,
                params={"public_key": self._public_url},
            ) as resp:
                resp.raise_for_status()
                data = await resp.json()
        return PublicResource(
            name=data["name"],
            modified=data["modified"],
            md5=data.get("md5", ""),
            sha256=data.get("sha256", ""),
            size=int(data.get("size", 0)),
        )

    async def download(self) -> bytes:
        async with aiohttp.ClientSession(timeout=self._timeout) as session:
            async with session.get(
                _DOWNLOAD_URL,
                params={"public_key": self._public_url},
            ) as resp:
                resp.raise_for_status()
                payload = await resp.json()
            href = payload["href"]
            async with session.get(href) as file_resp:
                file_resp.raise_for_status()
                return await file_resp.read()
