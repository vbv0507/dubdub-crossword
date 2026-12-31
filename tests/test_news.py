from pathlib import Path

import pytest
from lxml import html

import news
from common import check_date, save


def page(day, locked=False):
    return html.fromstring(f"""
        <meta property="article:published_time" content="{day}T20:00:00Z">
        <script type="application/ld+json">{{"isAccessibleForFree": "{str(not locked)}"}}</script>
        <h1>Test story</h1><div id="pcl-full-content"><p>{'word ' * 100}</p></div>""")


def test_ist_and_access():
    story = news.article(page("2025-02-09"), "url", "2025-02-10", "sports")
    assert story["published_date"] == "2025-02-10"
    with pytest.raises(ValueError, match="Wrong"):
        news.article(page("2025-02-09"), "url", "2025-02-09", "sports")
    with pytest.raises(ValueError, match="restricted"):
        news.article(page("2025-02-09", True), "url", "2025-02-10", "sports")


@pytest.mark.parametrize("date", ["20251201", "2025-02-30", "2999-12-01"])
def test_bad_date(date):
    with pytest.raises(ValueError):
        check_date(date)


def test_validate_cache(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    day = "2025-02-10"
    stories = [dict(title=str(i), url=news.SITE + "/article/" + str(i),
                    text="test", published_date=day, topic=news.TOPICS[i % 3]) for i in range(8)]
    save(Path("data/news/2025-02-10.json"), stories)
    assert news.collect(day) == stories
    with pytest.raises(ValueError, match="duplicate"):
        news.verify(stories + [stories[0]], day)
    with pytest.raises(ValueError, match="Wrong date"):
        news.verify(stories, "2025-02-09")
    with pytest.raises(ValueError, match="Need 8"):
        news.verify(stories[:7], day)


def test_archive_and_reuse(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []
    def fetch(method, url, **kwargs):
        calls.append(url)
        if url.endswith("robots.txt"):
            body = "User-agent: *\nAllow: /"
        elif "/archive/" in url:
            body = "".join(f'<a href="/article/{section}/item-{i}00000/">Read</a>'
                           for section in ["sports", "entertainment", "world"] for i in range(1, 4))
        else:
            body = f"""<h1>{url}</h1>
                <script type="application/ld+json">{{"datePublished":"2025-02-10T14:00:00+05:30"}}</script>
                <div itemprop="articleBody"><p>{'example ' * 100}</p></div>"""
        from types import SimpleNamespace
        return SimpleNamespace(text=body, content=body.encode())

    monkeypatch.setattr(news, "request", fetch)
    monkeypatch.setattr(news.time, "sleep", lambda seconds: None)
    first = news.collect("2025-02-10")
    assert len(first) == 9 and len(calls) == 11
    assert news.collect("2025-02-10") == first and len(calls) == 11
