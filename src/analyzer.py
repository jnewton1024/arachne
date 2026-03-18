import re
from bs4 import BeautifulSoup, Comment

from contracts import Finding, PageArtifact

class HTMLHintAnalyzer:
    def __init__(self):
        self.patterns = [
            re.compile(r"flag\{.*?\}", re.IGNORECASE),
            re.compile(r"ctf\{.*?\}", re.IGNORECASE),
            re.compile(r"\b(flag|ctf|token|secret|key|password|debug|hidden)\b", re.IGNORECASE),
        ]

    def analyze(self, artifact: PageArtifact) -> list[Finding]:
        findings = []
        if not artifact.html:
            return findings

        soup = BeautifulSoup(artifact.html, "lxml")

        comments = soup.find_all(string=lambda t: isinstance(t, Comment))
        for comment in comments:
            text = str(comment).strip()
            if text:
                findings.append(Finding(
                    url=artifact.url,
                    finding_type="html_comment",
                    content=text,
                    source=artifact.source_name,
                ))

        page_text = soup.get_text(" ", strip=True)
        for pattern in self.patterns:
            for match in pattern.finditer(page_text):
                findings.append(Finding(
                    url=artifact.url,
                    finding_type="pattern_match",
                    content=match.group(0),
                    source=artifact.source_name,
                ))

        for inp in soup.find_all("input", {"type": "hidden"}):
            blob = f'name="{inp.get("name", "")}" value="{inp.get("value", "")}"'
            findings.append(Finding(
                url=artifact.url,
                finding_type="hidden_input",
                content=blob,
                source=artifact.source_name,
            ))

        return findings