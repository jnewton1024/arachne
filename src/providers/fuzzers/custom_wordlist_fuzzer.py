from typing import AsyncIterator
from urllib.parse import urljoin, urlparse

import httpx

from contracts import Discovery
from providers.base import BaseFuzzer


class CustomWordlistFuzzer(BaseFuzzer):
    def __init__(self, wordlist_path: str, allowed_hosts: set[str]):
        super().__init__(name="custom_wordlist_fuzzer")
        self.wordlist_path = wordlist_path
        self.allowed_hosts = allowed_hosts
        self.client: httpx.AsyncClient | None = None
        self.words: list[str] = []

    async def startup(self) -> None:
        self.client = httpx.AsyncClient(
            follow_redirects=True,
            timeout=8.0,
            headers={"User-Agent": "Arachne/0.1"},
        )
        with open(self.wordlist_path, "r", encoding="utf-8") as f:
            self.words = [line.strip().lstrip("/") for line in f if line.strip() and not line.startswith("#")]

    async def shutdown(self) -> None:
        if self.client:
            await self.client.aclose()

    def _in_scope(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and parsed.netloc in self.allowed_hosts

    async def fuzz(self, base_urls: list[str]) -> AsyncIterator[Discovery]:
        assert self.client is not None

        seen: set[str] = set()

        for base_url in base_urls:
            normalized_base = base_url.rstrip("/") + "/"

            for word in self.words:
                candidate = urljoin(normalized_base, word)
                if candidate in seen or not self._in_scope(candidate):
                    continue
                seen.add(candidate)

                try:
                    resp = await self.client.get(candidate)
                except Exception:
                    continue

                if resp.status_code in {200, 204, 301, 302, 307, 401, 403}:
                    yield Discovery(
                        url=str(resp.url),
                        source_type="fuzzer",
                        source_name=self.name,
                        parent_url=base_url,
                        status_code=resp.status_code,
                        content_type=resp.headers.get("content-type", ""),
                        metadata={"word": word},
                    )