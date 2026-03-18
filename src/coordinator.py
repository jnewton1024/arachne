import asyncio

from contracts import Discovery


class ScanCoordinator:
    def __init__(self, crawlers, fuzzers, analyzer, store):
        self.crawlers = crawlers
        self.fuzzers = fuzzers
        self.analyzer = analyzer
        self.store = store
        self.discovery_queue: asyncio.Queue[Discovery] = asyncio.Queue()
        self.seen_urls: set[str] = set()

    async def startup(self):
        for provider in [*self.crawlers, *self.fuzzers]:
            await provider.startup()

    async def shutdown(self):
        for provider in [*self.crawlers, *self.fuzzers]:
            await provider.shutdown()

    async def _consume_discovery(self):
        while True:
            discovery = await self.discovery_queue.get()
            try:
                if discovery.url in self.seen_urls:
                    continue

                self.seen_urls.add(discovery.url)
                self.store.add_discovery(discovery)

                artifact = None
                for crawler in self.crawlers:
                    artifact = await crawler.fetch_artifact(discovery.url)
                    if artifact and artifact.html:
                        break

                if artifact and artifact.html:
                    findings = self.analyzer.analyze(artifact)
                    for finding in findings:
                        self.store.add_finding(finding)
            finally:
                self.discovery_queue.task_done()

    async def _run_crawler(self, crawler, seed_urls):
        async for discovery in crawler.crawl(seed_urls):
            await self.discovery_queue.put(discovery)

    async def _run_fuzzer(self, fuzzer, base_urls):
        async for discovery in fuzzer.fuzz(base_urls):
            await self.discovery_queue.put(discovery)

    async def run(self, seed_urls: list[str]):
        consumer = asyncio.create_task(self._consume_discovery())

        producers = []
        for crawler in self.crawlers:
            producers.append(asyncio.create_task(self._run_crawler(crawler, seed_urls)))
        for fuzzer in self.fuzzers:
            producers.append(asyncio.create_task(self._run_fuzzer(fuzzer, seed_urls)))

        await asyncio.gather(*producers)
        await self.discovery_queue.join()
        consumer.cancel()