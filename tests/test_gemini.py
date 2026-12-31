import pytest

from gemini import parse_reply


def test_join_answer_parts():
    parts = [
        {"thought": True, "text": "ignore this"},
        {"text": '```json\n{"items":'},
        {"text": '[]}\n```'},
    ]
    response = {"candidates": [{"content": {"parts": parts}}]}
    assert parse_reply(response) == {"items": []}


@pytest.mark.parametrize("data, message", [
    ({"promptFeedback": {"blockReason": "SAFETY"}}, "SAFETY"),
    ({"candidates": [{"finishReason": "MAX_TOKENS"}]}, "MAX_TOKENS"),
    ({"candidates": [{"finishReason": "RECITATION"}]}, "RECITATION"),
])
def test_explicit_stop(data, message):
    with pytest.raises(RuntimeError, match=message):
        parse_reply(data)


def test_empty_responses():
    with pytest.raises(ValueError, match="no candidates"):
        parse_reply({"candidates": []})
    with pytest.raises(ValueError, match="no answer text"):
        parse_reply({"candidates": [{"content": {"parts": []}}]})
