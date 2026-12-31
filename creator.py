import re

from pydantic import ValidationError

from gemini import Candidate, ask
from grid import build
from starter.check_puzzle import check

PROMPT = """Suggest three distinct crossword words per numbered article.
Use 3-9 letters. Include one 3-5 letter word per article when possible.
Write a short, specific clue without the answer.
Copy a short exact excerpt containing the answer and supporting the clue as proof.
Use zero-based article indices. Level 1 favours familiar headline facts, level 3
mixes headline and body facts, and level 5 uses indirect but fair body clues.
Vary picks on a retry."""


def candidates(items: list, stories: list, levels: dict) -> list:
    if not isinstance(items, list):
        raise ValueError("Expected a list of candidates")
    pool = []
    seen = set()
    evidence = []
    for story in stories:
        text = story["title"] + " " + story["text"]
        evidence.append(" ".join(text.lower().split()))
    for item in items:
        try:
            idea = Candidate.model_validate(item)
            story = stories[idea.article]
        except (ValidationError, IndexError):
            continue
        answer = idea.answer.upper()
        clue = idea.clue.strip()
        proof = " ".join(idea.proof.lower().split())
        if answer in seen or answer in re.sub("[^A-Z]", "", clue.upper()):
            continue
        if len(clue) < 8 or len(proof) < 12 or proof not in evidence[idea.article]:
            continue
        token = re.compile(rf"\b{answer}\b", re.I)
        if not token.search(proof):
            continue
        seen.add(answer)
        source = {key: story[key] for key in ("title", "url", "published_date")}
        word = dict(answer=answer, clue=clue, topic=story["topic"], source=source)
        # Negative priority puts easy headline terms first.
        priority = levels[word["topic"]] - 3 if token.search(source["title"]) else 0
        pool.append((priority, word))
    pool.sort(key=lambda pair: pair[0])
    return [word for priority, word in pool]


def validate(puzzle: dict, draft=False):
    errors = check(puzzle)
    if draft and puzzle["plays"] == [] and errors == ["need one play per persona"]:
        return
    if errors:
        raise ValueError(", ".join(errors))


def create(day: str, stories: list, strategy: dict, puzzle_id: str) -> dict:
    articles = []
    for i, story in enumerate(stories):
        articles.append(dict(article=i, topic=story["topic"], title=story["title"], text=story["text"]))
    levels = strategy["levels"]
    for attempt in range(1, 4):
        try:
            result = ask(PROMPT, dict(articles=articles, levels=levels, attempt=attempt))
            pool = candidates(result.get("items", []), stories, levels)
            grid, words = build(pool)
            puzzle = dict(puzzle_id=puzzle_id, news_date=day, grid=grid, words=words, plays=[])
            validate(puzzle, draft=True)
            return puzzle
        except ValueError as error:
            print(f"Creator try {attempt}: {error}")
    raise RuntimeError("Creator could not produce a valid draft after 3 tries.")
