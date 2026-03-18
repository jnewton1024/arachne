from providers.crawlers.custom_ctf_crawler import CustomCTFCrawler
from providers.fuzzers.custom_wordlist_fuzzer import CustomWordlistFuzzer


class ProviderRegistry:
    crawlers = {
        "custom_ctf": CustomCTFCrawler,
    }

    fuzzers = {
        "custom_wordlist": CustomWordlistFuzzer,
    }

    @classmethod
    def create_crawler(cls, provider_type: str, **kwargs):
        if provider_type not in cls.crawlers:
            raise ValueError(f"Unknown crawler provider: {provider_type}")
        return cls.crawlers[provider_type](**kwargs)

    @classmethod
    def create_fuzzer(cls, provider_type: str, **kwargs):
        if provider_type not in cls.fuzzers:
            raise ValueError(f"Unknown fuzzer provider: {provider_type}")
        return cls.fuzzers[provider_type](**kwargs)