import os
from datetime import date, timedelta
from pathlib import Path

from common import check_date, read, save
from creator import create, validate
from gemini import MODEL
from learning import BASELINE, review
from news import collect
from player import play_all
from report import write_report

OUT = Path("outputs")
LOG = OUT / "improvement_log.json"
FROZEN = Path("data/strategies/frozen.json")


def complete(puzzle: dict, stories: list, path: Path):
    play_all(puzzle, stories)
    validate(puzzle)  # Calls check() from the supplied check_puzzle.py.
    save(path, puzzle)
    print("Checked and saved", path)


def run(day: str, strategy: dict, name: str, folder: str) -> dict:
    print(f"{name} | {day} | Creator version {strategy['version']}", flush=True)
    stories = collect(day)
    puzzle = create(day, stories, strategy, name)
    complete(puzzle, stories, OUT / folder / f"{name}.json")
    return puzzle


def check_dates(days: list, count: int):
    if len(days) != count or len(set(days)) != count:
        raise ValueError(f"Use {count} different dates")
    for day in days:
        check_date(day)


def train(days: list):
    check_dates(days, 5)
    log = read(LOG) if LOG.exists() else []
    if log and (log[0]["dates"] != days or log[0]["model"] != MODEL):
        raise ValueError("Different run already exists. Start in a clean project copy.")
    strategy = log[-1]["after"] if log else BASELINE
    for i in range(len(log), 5):
        puzzle = run(days[i], strategy, f"round-{i+1}", "training")
        entry = review(puzzle, strategy)
        entry.update(round=i+1, model=MODEL, dates=days)
        entry["gap_change"] = entry["target_gap"] - log[-1]["target_gap"] if log else None
        log.append(entry)
        save(LOG, log)
        strategy = entry["after"]
        print("Target gap:", entry["target_gap"], "Next levels:", strategy["levels"])
    save(FROZEN, strategy)
    print("Five rounds complete. Creator is frozen.")


def evaluate(days: list):
    check_dates(days, 3)
    if not FROZEN.exists() or not LOG.exists():
        raise ValueError("Finish train before evaluate")
    log, strategy = read(LOG), read(FROZEN)
    if len(log) != 5 or strategy != log[-1]["after"] or MODEL != log[0]["model"]:
        raise ValueError("Training record, model or frozen strategy does not match")
    seen = {row["news_date"] for row in log}
    for path in (OUT / "drafts").glob("*.json"):
        seen.add(read(path)["news_date"])
    if seen.intersection(days):
        raise ValueError("Use unseen dates, excluding training and draft dates")
    submission = date.fromisoformat(os.getenv("SUBMISSION_DATE", "2027-01-03"))
    required = (submission - timedelta(days=1)).isoformat()
    if required not in days:
        raise ValueError(f"Include the day before submission: {required}")

    results = []
    for i, day in enumerate(days, 1):
        results.append(run(day, strategy, f"final-{i}", "final"))
    write_report(OUT / "one-page.md", log, results)
    print("All three files passed. See outputs/one-page.md.")
