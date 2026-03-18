from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from contracts import Discovery, PageArtifact


class BaseProvider(ABC):
    def __init__(self, name: str, enabled: bool = True):
        self.name = name
        self.enabled = enabled

    async def startup(self) -> None:
        pass

    async def shutdown(self) -> None:
        pass


class BaseCrawler(BaseProvider, ABC):
    @abstractmethod
    async def crawl(self, seed_urls: list[str]) -> AsyncIterator[Discovery]:
        raise NotImplementedError

    async def fetch_artifact(self, url: str) -> Optional[PageArtifact]:
        return None


class BaseFuzzer(BaseProvider, ABC):
    @abstractmethod
    async def fuzz(self, base_urls: list[str]) -> AsyncIterator[Discovery]:
        raise NotImplementedError