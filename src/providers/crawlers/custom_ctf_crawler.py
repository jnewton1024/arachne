from collections import deque
from typing import AsyncIterator
from urllib.parse import urljoin, urlparse, urldefrag

import httpx
from bs4 import BeautifulSoup

from contracts import Discovery, PageArtifact
from providers.base import BaseCrawler


class CustomCTFCrawler(BaseCrawler):
    def __init__(self, allowed_hosts: set[str], max_pages: int = 100):
        super().__init__(name="custom_ctf_crawler")
        self.allowed_hosts = allowed_hosts
        self.max_pages = max_pages
        self._client: httpx.AsyncClient | None = None

    async def startup(self) -> None:
        self._client = httpx.AsyncClient(
            follow_redirects=True,
            timeout=10.0,
            headers={"User-Agent": "Arachne/0.1"},
        )

    async def shutdown(self) -> None:
        if self._client:
            await self._client.aclose()

    def _normalize(self, url: str) -> str:
        url, _ = urldefrag(url)
        return url.rstrip("/")

    def _in_scope(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and parsed.netloc in self.allowed_hosts

    def _extract_links(self, base_url: str, html: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        links: set[str] = set()

        for tag in soup.find_all(["a", "link", "script", "iframe", "form"]):
            attr = "href" if tag.name in ["a", "link", "iframe"] else ("src" if tag.name == "script" else "action")
            value = tag.get(attr)
            if not value:
                continue
            full = self._normalize(urljoin(base_url, value))
            if self._in_scope(full):
                links.add(full)

        return list(links)

    async def crawl(self, seed_urls: list[str]) -> AsyncIterator[Discovery]:
        assert self._client is not None

        seen: set[str] = set()
        queue: deque[str] = deque(seed_urls)
        pages = 0

        while queue and pages < self.max_pages:
            current = self._normalize(queue.popleft())
            if current in seen or not self._in_scope(current):
                continue

            seen.add(current)

            try:
                resp = await self._client.get(current)
            except Exception:
                continue

            final_url = str(resp.url)
            content_type = resp.headers.get("content-type", "")

            yield Discovery(
                url=final_url,
                source_type="crawler",
                source_name=self.name,
                status_code=resp.status_code,
                content_type=content_type,
            )

            if "text/html" not in content_type:
                pages += 1
                continue

            for next_url in self._extract_links(final_url, resp.text):
                if next_url not in seen:
                    queue.append(next_url)
                    yield Discovery(
                        url=next_url,
                        source_type="crawler",
                        source_name=self.name,
                        parent_url=final_url,
                    )

            pages += 1

    async def fetch_artifact(self, url: str) -> PageArtifact | None:
        assert self._client is not None

        try:
            resp = await self._client.get(url)
        except Exception:
            return None

        content_type = resp.headers.get("content-type", "")
        html = resp.text if "text/html" in content_type else None

        return PageArtifact(
            url=str(resp.url),
            source_name=self.name,
            html=html,
            status_code=resp.status_code,
            headers=dict(resp.headers),
        )