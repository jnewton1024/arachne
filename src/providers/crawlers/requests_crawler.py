from typing import AsyncIterator
from urllib.parse import urljoin, urlparse, urldefrag

import httpx
from bs4 import BeautifulSoup

from contracts import Discovery, PageArtifact
from providers.base import BaseCrawler


class RequestsCrawler(BaseCrawler):
    def __init__(self, allowed_hosts: set[str], max_pages: int = 200):
        super().__init__(name="requests_crawler")
        self.allowed_hosts = allowed_hosts
        self.max_pages = max_pages
        self._client = None

    async def startup(self) -> None:
        self._client = httpx.AsyncClient(follow_redirects=True, timeout=10.0)

    async def shutdown(self) -> None:
        if self._client:
            await self._client.aclose()

    def _normalize(self, url: str) -> str:
        url, _ = urldefrag(url)
        return url.rstrip("/")

    def _in_scope(self, url: str) -> bool:
        host = urlparse(url).netloc
        return host in self.allowed_hosts

    async def crawl(self, seed_urls: list[str]) -> AsyncIterator[Discovery]:
        seen = set()
        queue = list(seed_urls)
        pages = 0

        while queue and pages < self.max_pages:
            current = self._normalize(queue.pop(0))
            if current in seen or not self._in_scope(current):
                continue

            seen.add(current)

            try:
                resp = await self._client.get(current)
            except Exception:
                continue

            content_type = resp.headers.get("content-type", "")
            yield Discovery(
                url=str(resp.url),
                source_type="crawler",
                source_name=self.name,
                status_code=resp.status_code,
                content_type=content_type,
            )

            if "text/html" not in content_type:
                continue

            soup = BeautifulSoup(resp.text, "lxml")
            for tag in soup.find_all(["a", "link", "script", "iframe", "form"]):
                attr = "href" if tag.name in ["a", "link", "iframe"] else ("src" if tag.name == "script" else "action")
                value = tag.get(attr)
                if not value:
                    continue
                next_url = self._normalize(urljoin(str(resp.url), value))
                if self._in_scope(next_url) and next_url not in seen:
                    queue.append(next_url)
                    yield Discovery(
                        url=next_url,
                        source_type="crawler",
                        source_name=self.name,
                        parent_url=str(resp.url),
                    )

            pages += 1

    async def fetch_artifact(self, url: str) -> PageArtifact | None:
        try:
            resp = await self._client.get(url)
            return PageArtifact(
                url=str(resp.url),
                source_name=self.name,
                html=resp.text if "text/html" in resp.headers.get("content-type", "") else None,
                status_code=resp.status_code,
                headers=dict(resp.headers),
            )
        except Exception:
            return None