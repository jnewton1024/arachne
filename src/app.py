import asyncio
from urllib.parse import urlparse
from pathlib import Path
import typer

from analyzer import HTMLHintAnalyzer
from coordinator import ScanCoordinator
from registry import ProviderRegistry
from storage import FindingStore

app = typer.Typer(help="Arachne")


async def run_scan(target: str):
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid target URL: {target}")

    allowed_hosts = {parsed.netloc}

    store = FindingStore()
    analyzer = HTMLHintAnalyzer()

    base_dir = Path(__file__).resolve().parent
    wordlist_path = base_dir / "wordlists" / "juice_shop_short.txt"

    crawlers = [
        ProviderRegistry.create_crawler(
            "custom_ctf",
            allowed_hosts=allowed_hosts,
            max_pages=80,
        )
    ]

    fuzzers = [
        ProviderRegistry.create_fuzzer(
            "custom_wordlist",
            wordlist_path=str(wordlist_path),
            allowed_hosts=allowed_hosts,
        )
    ]

    coordinator = ScanCoordinator(
        crawlers=crawlers,
        fuzzers=fuzzers,
        analyzer=analyzer,
        store=store,
    )

    await coordinator.startup()
    try:
        await coordinator.run([target])
    finally:
        await coordinator.shutdown()


@app.command()
def scan(target: str = "https://demo.owasp-juice.shop/"):
    asyncio.run(run_scan(target))


@app.command()
def ui(host: str = "127.0.0.1", port: int = 8000):
    import uvicorn
    uvicorn.run("api:app", host=host, port=port, reload=True)


@app.command()
def scan_and_ui(
    target: str = "https://demo.owasp-juice.shop/",
    host: str = "127.0.0.1",
    port: int = 8000,
):
    async def runner():
        scan_task = asyncio.create_task(run_scan(target))

        import threading
        import uvicorn

        def run_ui():
            uvicorn.run("api:app", host=host, port=port)

        t = threading.Thread(target=run_ui, daemon=True)
        t.start()

        await scan_task

    asyncio.run(runner())


if __name__ == "__main__":
    app()