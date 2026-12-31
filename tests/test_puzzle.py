import copy
import re
import subprocess
import sys

import pytest

import creator
import player
from common import TOPICS, save
from grid import build, fits, cells
from headlines import DAY, fixture, pool
from starter.check_puzzle import LIMIT, check


def draft():
    grid, words = build(pool())
    return dict(puzzle_id="offline-test-only", news_date=DAY, grid=grid, words=words, plays=[])


def test_grid():
    puzzle = draft()
    creator.validate(puzzle, draft=True)
    assert len(puzzle["words"]) == 8 and len(puzzle["grid"]) == 9
    assert all(len(row) == 9 for row in puzzle["grid"])
    assert draft() == puzzle
    puzzle["words"][0]["row"] += 1
    with pytest.raises(ValueError, match="grid has"):
        creator.validate(puzzle, draft=True)
    with pytest.raises(ValueError, match="layout"):
        build(pool()[:2])


def test_crossings_and_extra_runs():
    board = {(0, 1): "A", (1, 1): "B", (2, 1): "C"}
    path = cells(1, 0, "across", 3)
    assert fits(board, "ABC", path, "across")
    assert not fits(board, "AXC", path, "across")
    assert not fits(board, "CAT", cells(0, 2, "down", 3), "down")
    assert not fits(board, "CAT", cells(8, 8, "down", 3), "down")


def test_disconnected_and_unlisted_run():
    puzzle = draft()
    puzzle["grid"][0] = "X" + puzzle["grid"][0][1:]
    assert "words are not all connected" in check(puzzle)
    puzzle["grid"][0] = "XX" + puzzle["grid"][0][2:]
    assert any("XX" in error for error in check(puzzle))


def test_leaks_and_unsupported_answers():
    stories, items = fixture()
    levels = dict.fromkeys(TOPICS, 3)
    for bad in [dict(clue="K-E R.A.L-A today"), dict(proof="Kerala invented this sentence"),
                dict(answer="PARIS"), dict(article=-1), dict(answer="HI")]:
        assert creator.candidates([dict(items[0], **bad)], stories, levels) == []


@pytest.mark.parametrize("name,limit", LIMIT.items())
def test_private_views_and_streak(monkeypatch, name, limit):
    puzzle = draft()
    stories, _ = fixture()
    for story in stories:
        story["text"] = "private-" + story["topic"]
    views = []
    def blank(prompt, view):
        views.append(copy.deepcopy(view))
        return {"guesses": {key: [] for key in view["clues"]}}
    monkeypatch.setattr(player, "ask", blank)
    result = player.play(puzzle, stories, name)
    assert result["gave_up"] and len(result["attempts"]) == limit
    assert len(views) == 1 and len(views[0]["clues"]) == 8
    assert len({a["word"] for a in result["attempts"]}) == limit
    for view in views:
        assert set(view) == {"persona", "reading", "clues", "grid"}
        assert all(set(row) <= set("#.") for row in view["grid"])
        for clue in view["clues"].values():
            assert set(clue) == {"row", "col", "direction", "clue", "length"}
        for item, article in zip(view["reading"], stories):
            if name == article["topic"] + "_fan":
                assert item["text"] == article["text"]
            else:
                assert item == {"title": article["title"]}


def test_reset_and_reveal(monkeypatch):
    puzzle = draft()
    third = puzzle["words"][2]
    def scripted(prompt, view):
        options = {key: [] for key in view["clues"]}
        options[third["id"]] = [third["answer"]]
        return {"guesses": options}
    monkeypatch.setattr(player, "ask", scripted)
    result = player.play(puzzle, fixture()[0], "sports_fan")
    assert result["words_solved"] == 1 and len(result["attempts"]) == 6 and result["gave_up"]
    assert result["attempts"][2]["guess"] == third["answer"]


def test_crossing_selects_compatible_option(monkeypatch):
    puzzle = draft()
    first = puzzle["words"][0]
    def respond(prompt, view):
        options = {}
        for key, clue in view["clues"].items():
            options[key] = ["Z" * clue["length"], "A" * clue["length"]]
        options[first["id"]] = [first["answer"]]
        return {"guesses": options}
    monkeypatch.setattr(player, "ask", respond)
    result = player.play(puzzle, fixture()[0], "sports_fan")
    assert result["attempts"][1]["guess"] == ""
    assert player.choose(["WRONG", "SEA", "STEEL"], "S.E..") == "STEEL"
    assert player.choose(["O'Neal"], "O....") == "ONEAL"


def headline_guess(prompt, view):
    # Offline test only. Rank title words by clue overlap and confirmed letters.
    options = {}
    for key, clue in view["clues"].items():
        best = 0
        options[key] = []
        path = cells(clue["row"]-1, clue["col"]-1, clue["direction"], clue["length"])
        tokens = set(re.findall("[A-Z]+", clue["clue"].upper()))
        for article in view["reading"]:
            words = re.findall("[A-Z]+", article["title"].upper())
            score = len(tokens.intersection(words))
            for word in words:
                if score <= best or word in tokens or len(word) != clue["length"]:
                    continue
                if all(view["grid"][r][c] in (".", char) for (r, c), char in zip(path, word)):
                    best, options[key] = score, [word]
    return {"guesses": options}


def test_offline_checker(monkeypatch, tmp_path):
    puzzle = draft()
    monkeypatch.setattr(player, "ask", headline_guess)
    player.play_all(puzzle, fixture()[0])
    assert check(puzzle) == []
    path = tmp_path / "offline-test-only.json"
    save(path, puzzle)
    subprocess.run([sys.executable, "starter/check_puzzle.py", path], check=True)


def test_bad_reply(monkeypatch):
    monkeypatch.setattr(player, "ask", lambda prompt, view: {})
    with pytest.raises(RuntimeError, match="3 tries"):
        player.play(draft(), fixture()[0], "sports_fan")


def test_retry_missing_entry(monkeypatch):
    replies = iter([{"guesses": {"9D": []}}, {"guesses": {"1A": ["CAT"]}}])
    monkeypatch.setattr(player, "ask", lambda *args: next(replies))
    assert player.suggestions({"clues": {"1A": {}}}) == {"1A": ["CAT"]}
