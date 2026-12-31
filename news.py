import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from lxml import etree, html

from common import IST, TOPICS, check_date, read, request, save

SITE = "https://indianexpress.com"
AGENT = "DubdubCrossword/1.0"
HEADERS = {"User-Agent": AGENT}
SECTIONS = {
    "sports": "sports", "entertainment": "entertainment",
    "world": "current_affairs", "business": "current_affairs",
    "technology": "current_affairs", "political-pulse": "current_affairs",
}


def get_page(url: str, rules: RobotFileParser):
    if not rules.can_fetch(AGENT, url):
        raise ValueError("Publisher disallows access")
    time.sleep(1)
    try:
        response = request("GET", url, headers=HEADERS)
        return html.fromstring(response.content.decode("utf-8"))
    except etree.ParserError:
        raise ValueError("Empty page") from None


def article(page, url: str, day: str, topic: str) -> dict:
    times = page.xpath('//meta[@property="article:published_time" or @itemprop="datePublished"]/@content')
    metadata = " ".join(page.xpath('//script[@type="application/ld+json"]/text()'))
    if not times:
        times = re.findall(r'"datePublished"\s*:\s*"([^"]+)"', metadata)
    if not times:
        raise ValueError("Missing publication date")
    published = datetime.fromisoformat(times[0])
    if published.tzinfo:
        published = published.astimezone(IST)
    if published.date().isoformat() != day:
        raise ValueError("Wrong publication date")

    title = page.xpath("normalize-space(//h1)")
    body = page.xpath('//*[@id="pcl-full-content" or @itemprop="articleBody"]//p')
    text = "\n".join(p.text_content().strip() for p in body)
    locked = re.search(r'"isAccessibleForFree"\s*:\s*"?false', metadata, re.I)
    if locked or not title or len(text.split()) < 90 or "subscribe to read" in page.text_content().lower():
        raise ValueError("Missing or restricted article")
    return dict(title=title, url=url, published_date=day, topic=topic, text=text)


def verify(stories: list, day: str):
    titles, urls, topics = set(), set(), set()
    for story in stories:
        url = story["url"]
        title = re.sub("[^a-z0-9]", "", story["title"].lower())
        if not title or title in titles or url in urls or not url.startswith(SITE + "/article/"):
            raise ValueError("Invalid or duplicate article")
        if story["published_date"] != day or not story["text"].strip():
            raise ValueError("Wrong date or missing text")
        titles.add(title)
        urls.add(url)
        topics.add(story["topic"])
    if len(stories) < 8 or topics != set(TOPICS):
        raise ValueError(f"{day}: Need 8 articles across all three topics. Found {len(stories)}.")


def collect(day: str) -> list:
    path = Path("data/news") / f"{check_date(day)}.json"
    cached = path.exists()
    stories = read(path) if cached else fetch(day)
    verify(stories, day)
    if not cached:
        save(path, stories)
    return stories


def fetch(day: str) -> list:
    rules = RobotFileParser()
    robots = request("GET", SITE + "/robots.txt", headers=HEADERS)
    rules.parse(robots.text.splitlines())
    archive = f"{SITE}/archive/{day.replace('-', '/')}/"
    stories, visited = {}, set()
    counts = dict.fromkeys(TOPICS, 0)
    for number in range(1, 7):
        suffix = "" if number == 1 else f"page/{number}/"
        try:
            page = get_page(archive + suffix, rules)
        except ValueError as error:
            print(f"Archive page {number}: {error}")
            break
        for link in page.xpath("//a/@href"):
            url = urljoin(SITE, link).split("?")[0].split("#")[0]
            if not url.startswith(SITE + "/article/") or url in visited:
                continue
            topic = SECTIONS.get(url.split("/")[4])
            if not topic or counts[topic] == 4 or not re.search(r"-\d{6,}/?$", url):
                continue
            visited.add(url)
            try:
                story = article(get_page(url, rules), url, day, topic)
            except ValueError as error:
                print(f"Skipping {url} ({error})")
                continue
            title = re.sub("[^a-z0-9]", "", story["title"].lower())
            if title and title not in stories:
                stories[title] = story
                counts[topic] += 1
        if min(counts.values()) >= 3 or len(visited) >= 36:
            break
    return list(stories.values())
