import copy

import pytest

import common
import creator
import experiment
import gemini
import player
from headlines import fixture
from learning import BASELINE, distance, review
from test_puzzle import draft, headline_guess


def outcome(score):
    puzzle = draft()
    answers = [word["answer"] for word in puzzle["words"]]
    attempts = []
    for i, word in enumerate(puzzle["words"]):
        attempts.append(dict(word=word["id"], guess=answers[i] if i < score else ""))
        if len(attempts) - score == 3:
            break
    puzzle["plays"] = [dict(persona="sports_fan", attempts=attempts,
                            words_solved=score, gave_up=len(attempts)-score == 3)]
    return puzzle


@pytest.mark.parametrize("score,step", [(0, -1), (4, -1), (5, 0), (6, 0), (7, 1), (8, 1)])
def test_feedback(score, step):
    entry = review(outcome(score), BASELINE)
    assert sum(entry["after"]["levels"].values()) == 9 + step
    assert entry["before"] == BASELINE
    assert entry["target_gap"] == distance(score)
    assert sum(row["missed"] for row in entry["clues"].values()) == min(8-score, 3)


def test_bounds():
    strategy = BASELINE
    for _ in range(6):
        strategy = review(outcome(0), strategy)["after"]
    assert min(strategy["levels"].values()) == 1
    for _ in range(6):
        strategy = review(outcome(8), strategy)["after"]
    assert max(strategy["levels"].values()) == 5


def test_mock_experiment(tmp_path, monkeypatch):
    # All mock artifacts stay in pytest's disposable directory.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SUBMISSION_DATE", "2025-03-09")
    limits = player.LIMIT.copy()
    prompt = player.PROMPT
    calls = []
    def mock_news(day):
        stories, _ = fixture()
        for story in stories:
            story["published_date"] = day
        return stories

    def mock_creator(instruction, data):
        calls.append(copy.deepcopy(data["levels"]))
        return {"items": fixture()[1]}

    monkeypatch.setattr(experiment, "collect", mock_news)
    monkeypatch.setattr(creator, "ask", mock_creator)
    monkeypatch.setattr(player, "ask", headline_guess)
    days = [f"2025-03-0{i}" for i in range(1, 9)]
    with pytest.raises(ValueError, match="different"):
        experiment.train([days[0]] * 5)
    with pytest.raises(ValueError, match="Finish"):
        experiment.evaluate(days[5:])
    experiment.train(days[:5])
    experiment.train(days[:5])  # Resume must not replay completed rounds.
    log = common.read(experiment.LOG)
    assert len(calls) == len(log) == 5
    for i, entry in enumerate(log):
        assert entry["before"] == (BASELINE if i == 0 else log[i-1]["after"])
        assert entry["after"]["version"] == i + 1
        assert calls[i] == entry["before"]["levels"]
        assert set(entry["readers"]) == set(limits)
    with pytest.raises(ValueError, match="unseen"):
        experiment.evaluate([days[0], days[6], days[7]])
    with pytest.raises(ValueError, match="before submission"):
        experiment.evaluate([days[5], days[6], "2025-02-21"])
    frozen = experiment.FROZEN.read_bytes()
    experiment.evaluate(days[5:])
    assert len(calls) == 8 and calls[-3:] == [log[-1]["after"]["levels"]] * 3
    assert experiment.FROZEN.read_bytes() == frozen
    assert common.read(experiment.LOG) == log
    assert player.LIMIT == limits and player.PROMPT == prompt
    assert (experiment.OUT / "one-page.md").exists()


def test_api_errors(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        gemini.ask("test", {})
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    response = common.requests.Response()
    response.status_code = 429
    tries = []
    monkeypatch.setattr(common.time, "sleep", tries.append)
    monkeypatch.setattr(common.requests, "request", lambda *args, **kwargs: response)
    with pytest.raises(RuntimeError, match="429"):
        gemini.ask("test", {})
    assert len(tries) == 2
    response.status_code = 200
    with pytest.raises(ValueError, match="invalid JSON"):
        gemini.ask("test", {})


def test_creator_retries(monkeypatch):
    replies = iter([{}, {"items": []}, {"items": fixture()[1]}])
    monkeypatch.setattr(creator, "ask", lambda *args: next(replies))
    puzzle = creator.create("2025-02-10", fixture()[0], BASELINE, "offline-test")
    creator.validate(puzzle, draft=True)


def test_interrupted_play_reuses_first_reader(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(gemini, "next_call", 0)
    monkeypatch.setattr(common.time, "sleep", lambda seconds: None)
    calls = []

    def send(method, url, **options):
        import json
        view = json.loads(options["json"]["contents"][0]["parts"][0]["text"])
        calls.append(view["persona"])
        if len(calls) == 2:
            raise RuntimeError("HTTP 429")
        output = {"guesses": {key: [] for key in view["clues"]}}
        response = common.requests.Response()
        response.status_code = 200
        part = {"text": json.dumps(output)}
        response._content = json.dumps({"candidates": [{"content": {"parts": [part]}}]}).encode()
        return response

    monkeypatch.setattr(gemini, "request", send)
    puzzle = draft()
    stories = fixture()[0]
    with pytest.raises(RuntimeError, match="429"):
        player.play_all(puzzle, stories)
    assert not puzzle["plays"]
    player.play_all(puzzle, stories)
    assert calls == ["sports_fan", "entertainment_fan", "entertainment_fan", "current_affairs_fan"]
    creator.validate(puzzle)
