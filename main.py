import argparse
from pathlib import Path

from common import read, save
from creator import create, validate
from experiment import OUT, complete, evaluate, train
from learning import BASELINE
from news import collect


def main():
    parser = argparse.ArgumentParser(description="Create and play news crosswords")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("collect", "create"):
        commands.add_parser(name).add_argument("--date", required=True)
    commands.add_parser("play").add_argument("--puzzle", type=Path, required=True)
    for name, count in (("train", 5), ("evaluate", 3)):
        commands.add_parser(name).add_argument("--dates", nargs=count, required=True)
    args = parser.parse_args()

    if args.command == "collect":
        print(len(collect(args.date)), "articles cached")
    elif args.command == "create":
        puzzle = create(args.date, collect(args.date), BASELINE, "draft-" + args.date)
        path = OUT / "drafts" / f"{args.date}.json"
        save(path, puzzle)
        print("Draft saved to", path)
    elif args.command == "play":
        puzzle = read(args.puzzle)
        validate(puzzle, draft=True)
        day = puzzle["news_date"]
        complete(puzzle, collect(day), OUT / "played" / f"{day}.json")
        for result in puzzle["plays"]:
            print(result["persona"], result["words_solved"], "/ 8")
    elif args.command == "train":
        train(args.dates)
    else:
        evaluate(args.dates)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as error:
        raise SystemExit(f"Error: {error}")
