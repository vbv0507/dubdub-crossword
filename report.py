def write_report(path, log: list, puzzles: list):
    rows = []
    hits = 0
    for puzzle in puzzles:
        scores = [play["words_solved"] for play in puzzle["plays"]]
        hits += sum(score in (5, 6) for score in scores)
        rows.append(f"| {puzzle['news_date']} | {scores[0]} | {scores[1]} | {scores[2]} |")
    table = "\n".join(rows)
    gaps = [entry["target_gap"] for entry in log]
    trend = "unchanged"
    if gaps[-1] < gaps[0]:
        trend = "closer to the target"
    elif gaps[-1] > gaps[0]:
        trend = "further from the target"
    levels = log[-1]["after"]["levels"]

    path.write_text(f"""# Learning from crossword readers
Vaibhav Rai | dubdub AI Engineer assignment

## Design
I used {log[0]['model']} to suggest clues and rank guesses. Python verifies the evidence and fits eight words by backtracking. This lets me check crossings directly. A simple loop covers the five rounds without a graph framework.

## What changed
All topics started at 3 out of 5. Below five solves, a reader votes to ease the topic they missed most. Above six, they vote to harden the topic they solved most. Opposing votes cancel. Each topic can move one step per round. Higher levels favour less direct clues and article details.

The final levels were sports {levels['sports']}, entertainment {levels['entertainment']} and current affairs {levels['current_affairs']}.

The combined distance from 5-6 solves was {gaps} across the rounds. Zero is ideal. Round five was {trend} compared with round one. Different stories each day make it hard to isolate the effect of the changes. The fifth update was used only on unseen dates.

## Frozen evaluation
| Date | Sports | Entertainment | Current affairs |
|---|---:|---:|---:|
{table}

**{hits} of 9** scores were in range. Each score is out of eight.

## Limitations
Readers rank guesses once. Crossings narrow the choices, but people can think of new answers or revisit clues. A source excerpt confirms the answer appears in the news. The checker cannot tell whether a clue is ambiguous or enjoyable.
""", encoding="utf-8")
