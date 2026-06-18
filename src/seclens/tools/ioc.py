from __future__ import annotations

import re
from urllib.parse import urlparse

from ..models import IOC

URL_RE = re.compile(
    r"\b(?:hxxps?|https?)://[^\s<>'\"）)]+",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
HASH_RE = re.compile(r"\b(?:[a-fA-F0-9]{32}|[a-fA-F0-9]{40}|[a-fA-F0-9]{64})\b")


def normalize_indicator(value: str) -> str:
    return (
        value.strip()
        .rstrip(".,;:!?，。；：！？、)]}\"'")
        .replace("hxxp://", "http://")
        .replace("hxxps://", "https://")
        .replace("[.]", ".")
        .replace("(.)", ".")
    )


def extract_iocs(text: str, source: str = "text") -> list[IOC]:
    indicators: list[IOC] = []
    seen: set[tuple[str, str]] = set()

    def add(kind: str, value: str, item_source: str = source) -> None:
        normalized = normalize_indicator(value)
        key = (kind, normalized.lower())
        if normalized and key not in seen:
            seen.add(key)
            indicators.append(IOC(kind=kind, value=normalized, source=item_source))

    for url in URL_RE.findall(text):
        add("url", url)
        parsed = urlparse(normalize_indicator(url))
        if parsed.hostname:
            add("domain", parsed.hostname, source)

    for email in EMAIL_RE.findall(text):
        add("email", email)
        domain = email.rsplit("@", 1)[-1]
        add("domain", domain)

    for ip in IPV4_RE.findall(text):
        add("ip", ip)

    for hash_value in HASH_RE.findall(text):
        add("hash", hash_value)

    return indicators


def extract_from_urls(urls: list[str], source: str = "case.urls") -> list[IOC]:
    combined = "\n".join(urls)
    return extract_iocs(combined, source=source)
