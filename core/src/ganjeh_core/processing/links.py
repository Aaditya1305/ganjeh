"""Fetch a web page safely and extract its main text.

SSRF guard: only http(s), only public IP addresses (checked for every
redirect hop), a byte cap on the body, and a short timeout. DNS rebinding
between the check and the connection remains a theoretical gap, documented
in SECURITY.md; deployments should also run the worker without access to
internal networks.
"""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import httpx
import trafilatura

from ganjeh_core.text import normalize

URL_RE = re.compile(r"https?://[^\s<>\"'«»]+", re.IGNORECASE)
_TRAILING = ".,;:!?)]}،؛؟»"
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
USER_AGENT = "GanjehBot/0.1 (+https://github.com/Abolfazlrwm/ganjeh)"


class FetchError(Exception):
    """The URL is not allowed or could not be fetched; ``code`` is safe to log."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Page:
    url: str
    content_type: str
    body: bytes


@dataclass(frozen=True)
class Extracted:
    title: str | None
    text: str


def find_urls(text: str) -> list[str]:
    return [m.group(0).rstrip(_TRAILING) for m in URL_RE.finditer(text)]


def is_public_address(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


async def _resolve(host: str, port: int) -> list[str]:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise FetchError("dns_failed") from exc
    return [str(info[4][0]) for info in infos]


async def check_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError("bad_scheme")
    if parts.username or parts.password:
        raise FetchError("credentials_in_url")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    addresses = await _resolve(parts.hostname, port)
    if not addresses or not all(is_public_address(a) for a in addresses):
        raise FetchError("private_address")


async def fetch(
    url: str, *, max_bytes: int, timeout_s: float = 15.0, client: httpx.AsyncClient | None = None
) -> Page:
    own_client = client is None
    http = client or httpx.AsyncClient(timeout=timeout_s, headers={"User-Agent": USER_AGENT})
    try:
        current = url
        for _hop in range(4):
            await check_url(current)
            async with http.stream("GET", current, follow_redirects=False) as response:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise FetchError("bad_redirect")
                    current = urljoin(current, location)
                    continue
                if response.status_code >= 400:
                    raise FetchError(f"http_{response.status_code}")
                body = bytearray()
                async for piece in response.aiter_bytes():
                    body.extend(piece)
                    if len(body) > max_bytes:
                        raise FetchError("too_large")
                content_type = response.headers.get("content-type", "").split(";")[0].strip()
                return Page(str(response.url), content_type.lower(), bytes(body))
        raise FetchError("too_many_redirects")
    except httpx.HTTPError as exc:
        raise FetchError(f"transport_{type(exc).__name__}") from exc
    finally:
        if own_client:
            await http.aclose()


def extract_html(html: str) -> Extracted:
    text = trafilatura.extract(html, include_comments=False, include_tables=True, favor_recall=True)
    title: str | None = None
    metadata = trafilatura.extract_metadata(html)
    if metadata is not None and metadata.title:
        title = metadata.title
    elif match := _TITLE_RE.search(html):
        title = match.group(1)
    return Extracted(title=normalize(title) if title else None, text=normalize(text or ""))
