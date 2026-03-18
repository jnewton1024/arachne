from typing import AsyncIterator
from contracts import Discovery, PageArtifact
from providers.base import BaseCrawler

class PlaywrightCrawler(BaseCrawler):
    def __init__(self, allowed_hosts: set[str], max_pages: int = 100):
        super().__init__(name="playwright_crawler")
        self.allowed_hosts = allowed_hosts
        self.max_pages = max_pages
        self.browser = None
        self.playwright = None

    async def startup(self) -> None:
        from playwright.async_api import async_playwright
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)

    async def shutdown(self) -> None:
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def crawl(self, seed_urls: list[str]) -> AsyncIterator[Discovery]:
        for url in seed_urls:
            yield Discovery(
                url=url,
                source_type="crawler",
                source_name=self.name,
            )

    async def fetch_artifact(self, url: str) -> PageArtifact | None:
        page = await self.browser.new_page()
        try:
            response = await page.goto(url, wait_until="networkidle", timeout=10000)
            html = await page.content()
            return PageArtifact(
                url=url,
                source_name=self.name,
                html=html,
                status_code=response.status if response else None,
                metadata={"rendered": True},
            )
        finally:
            await page.close()