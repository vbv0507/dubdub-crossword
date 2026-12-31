import json
import math
import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

TOPICS = ("sports", "entertainment", "current_affairs")
IST = timezone(timedelta(hours=5, minutes=30))


def check_date(day: str) -> str:
    value = date.fromisoformat(day)
    if value.isoformat() != day or value > datetime.now(IST).date():
        raise ValueError(f"Invalid or future news date: {day}")
    return day


def read(path: Path):
    text = path.read_text(encoding="utf-8")
    return json.loads(text)


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def quota_wait(response, attempt: int) -> int:
    text = response.text or ""
    if re.search(r"per[ _-]?day|daily quota|daily limit", text, re.I):
        raise RuntimeError("HTTP 429: daily Gemini quota reached. Check AI Studio and resume after reset.")
    if re.search(r"limit:\s*0\b", text, re.I):
        raise RuntimeError("HTTP 429: zero quota for this model. Check project limits in AI Studio.")

    # Gemini can put the wait in a Retry-After header or a RetryInfo detail.
    header = response.headers.get("Retry-After", "")
    hint = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', text)
    seconds = int(header) if header.isdigit() else 0
    if hint:
        seconds = max(seconds, math.ceil(float(hint.group(1))))
    if seconds > 300:
        raise RuntimeError(f"HTTP 429: wait at least {seconds} seconds, then resume.")
    delay = max(15, seconds + 1) if seconds else 65
    return delay * (2 ** attempt)


def request(method: str, url: str, **options):
    for attempt in range(3):
        wait = 2 ** (attempt + 1)
        try:
            response = requests.request(method, url, timeout=60, allow_redirects=False, **options)
            if response.status_code == 200:
                return response
            if method == "GET" and response.status_code in (403, 404, 410):
                raise ValueError(f"Page unavailable (HTTP {response.status_code})")
            reason = f"HTTP {response.status_code}"
            if response.status_code == 429 and method == "POST":
                wait = quota_wait(response, attempt)
            if response.status_code not in (408, 429, 500, 502, 503, 504):
                break
        except requests.RequestException as error:
            reason = type(error).__name__
        if attempt < 2:
            print(f"{reason}, retrying in {wait}s: {url}", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{reason} for {url}. Check network, access and API quota.")
