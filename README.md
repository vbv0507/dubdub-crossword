# News crossword engine

A Python program that creates a connected 9 by 9 crossword from one day of news. Three independent readers try the same eight clues. The Creator adjusts the next puzzle using the readers' attempts, aiming for five or six solves per reader.

## Setup

Use Python 3.11 or later. From the repository root in PowerShell, run

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m pytest -q
& $py starter/check_puzzle.py starter/sample_puzzle.json
```

The tests work offline. For live runs, copy the template once and add your Gemini API key locally.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Live runs use the public Indian Express archive and the Gemini API. A puzzle normally needs four model requests before retries. Article text goes to Gemini, so use sources you are permitted to process. The API key, article cache, replies and generated files are ignored by Git.

## Run a single puzzle

```powershell
& $py main.py collect --date 2026-12-20
& $py main.py create --date 2026-12-20
& $py main.py play --puzzle outputs/drafts/2026-12-20.json
& $py starter/check_puzzle.py outputs/played/2026-12-20.json
```

## Train and evaluate

These are the dates used for the 31 December 2026 run. For a new experiment, start in a fresh folder and set SUBMISSION_DATE in .env to the actual submission date. Pick three unused evaluation dates including the day before submission.

```powershell
& $py main.py train --dates 2026-12-21 2026-12-22 2026-12-23 2026-12-24 2026-12-25
& $py main.py evaluate --dates 2026-12-28 2026-12-29 2026-12-30
& $py starter/check_puzzle.py outputs/final/final-1.json outputs/final/final-2.json outputs/final/final-3.json
```

Each training round saves a checked puzzle and appends to `outputs/improvement_log.json`. Rerun the same training command to resume after a quota reset. Keep the model and settings fixed. After five rounds, `data/strategies/frozen.json` holds the final strategy. Evaluation writes three puzzle files under `outputs/final` and a summary in `outputs/one-page.md`.

## How it works

1. **Collect**. Check original publication dates in Indian time and reject incomplete, duplicate or restricted articles.
2. **Create**. Gemini suggests words, clues and supporting quotes. Python checks the quotes against the articles and keeps the source links.
3. **Place words**. Start near the centre. Try crossing a matching letter, reject collisions and add the word to a copy of the board. If later words cannot fit, return to the earlier board and try another crossing. Each starting layout allows up to 150 trial placements.
4. **Play**. Each reader sees every headline and full text only for their topic. The model ranks guesses once. Python checks length and confirmed crossings before attempting a guess. Correct guesses reset the streak. Sports, entertainment and current affairs stop after 3, 4 and 6 consecutive misses respectively.
5. **Learn**. Below five solves, ease the topic with the most misses. Above six, make the most solved topic harder. Combine votes and change each topic by at most one level per round. Only the Creator settings change.

## Observed results

The combined distance from the target range was 3, 2, 2, 4 and 2 over five training rounds. Final difficulty levels were 4 for sports, 2 for entertainment and 5 for current affairs.

| News date | Sports | Entertainment | Current affairs |
| --- | ---: | ---: | ---: |
| 28 Dec 2026 | 8 | 7 | 8 |
| 29 Dec 2026 | 6 | 5 | 6 |
| 30 Dec 2026 | 6 | 7 | 8 |

Four of nine scores fell in range. The other five were high. Some clues could be solved from a general definition. The checker verifies the grid and play records, while clue quality still needs human review. Different daily articles make it difficult to isolate the effect of the strategy. New runs can vary with archive availability and model responses.
