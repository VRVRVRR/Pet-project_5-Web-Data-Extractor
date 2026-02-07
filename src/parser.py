from typing import Optional
import requests
from bs4 import BeautifulSoup
from .rules import Rule

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; WebContentExtractor/1.0)"
}


class PageFetchError(Exception):
    pass


def fetch_html(url: str, timeout: int = 12) -> BeautifulSoup:
    try:
        resp = requests.get(url, timeout=timeout, headers=DEFAULT_HEADERS)
        if resp.status_code != 200:
            raise PageFetchError(f"HTTP {resp.status_code}")
        return BeautifulSoup(resp.text, "lxml")
    except requests.RequestException as e:
        raise PageFetchError(str(e)) from e


def extract_value(soup: BeautifulSoup, rule: Rule) -> str:
    """
    Повертає перший знайдений текст за правилом.
    Якщо елементів кілька — беремо перший.
    Якщо нічого не знайдено — "Tag not found".
    """
    name, attrs = rule.as_bs4_kwargs()
    el = soup.find(name=name, attrs=attrs)
    if not el:
        return "Tag not found"
    # текст елемента
    text = el.get_text(strip=True)
    return text if text else "(empty)"
