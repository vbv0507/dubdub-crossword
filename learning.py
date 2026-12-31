from common import TOPICS

BASELINE = {"version": 0, "levels": dict.fromkeys(TOPICS, 3)}


def distance(score: int) -> int:
    if score < 5:
        return 5 - score
    return max(0, score - 6)


def review(puzzle: dict, strategy: dict) -> dict:
    words = {word["id"]: word for word in puzzle["words"]}
    clues = {key: dict(topic=w["topic"], solved=0, missed=0) for key, w in words.items()}
    votes = dict.fromkeys(TOPICS, 0)
    readers = {}
    for play in puzzle["plays"]:
        name, score = play["persona"], play["words_solved"]
        topics, misses = [], []
        for attempt in play["attempts"]:
            key = attempt["word"]
            correct = attempt["guess"] == words[key]["answer"]
            if correct:
                clues[key]["solved"] += 1
            else:
                clues[key]["missed"] += 1
                misses.append(attempt)
            if (score < 5 and not correct) or (score > 6 and correct):
                topics.append(words[key]["topic"])

        reason = "Within target. Keep difficulty."
        if topics:
            # Prefer the reader's own topic when counts tie.
            favourite = name.removesuffix("_fan")
            topic = max([favourite, *TOPICS], key=topics.count)
            if score < 5:
                votes[topic] -= 1
                reason = f"Ease {topic}: {topics.count(topic)} misses in this topic."
            else:
                votes[topic] += 1
                reason = f"Harden {topic}: {topics.count(topic)} correct in this topic."
        stop = "miss limit" if play["gave_up"] else "all clues attempted"
        if score == 8:
            stop = "solved all"
        readers[name] = dict(solved=score, misses=len(misses), wrong_guesses=misses,
                             stopped=stop, reason=reason)

    levels = strategy["levels"].copy()
    for topic, vote in votes.items():
        if vote > 0:
            levels[topic] = min(5, levels[topic] + 1)
        elif vote < 0:
            levels[topic] = max(1, levels[topic] - 1)
    updated = dict(version=strategy["version"] + 1, levels=levels)
    gap = sum(distance(play["words_solved"]) for play in puzzle["plays"])
    return dict(news_date=puzzle["news_date"], readers=readers, clues=clues,
                target_gap=gap, before=strategy, votes=votes, after=updated)
