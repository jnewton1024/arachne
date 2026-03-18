import asyncio
import json
from typing import AsyncIterator

from contracts import Discovery
from providers.base import BaseFuzzer


class FFUFFuzzer(BaseFuzzer):
    def __init__(self, wordlist: str, match_codes: str = "200,204,301,302,307,401,403"):
        super().__init__(name="ffuf")
        self.wordlist = wordlist
        self.match_codes = match_codes

    async def fuzz(self, base_urls: list[str]) -> AsyncIterator[Discovery]:
        for base_url in base_urls:
            proc = await asyncio.create_subprocess_exec(
                "ffuf",
                "-u", f"{base_url.rstrip('/')}/FUZZ",
                "-w", self.wordlist,
                "-mc", self.match_codes,
                "-json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            assert proc.stdout is not None

            async for raw_line in proc.stdout:
                line = raw_line.decode(errors="ignore").strip()
                if not line:
                    continue

                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if "url" in item:
                    yield Discovery(
                        url=item["url"],
                        source_type="fuzzer",
                        source_name=self.name,
                        status_code=item.get("status"),
                        metadata=item,
                    )

            await proc.wait()