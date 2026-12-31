DIRECTIONS = {"across": (0, 1), "down": (1, 0)}


def cells(row: int, col: int, direction: str, length: int) -> list:
    dr, dc = DIRECTIONS[direction]
    return [(row + i * dr, col + i * dc) for i in range(length)]


def starts(board: dict, answer: str):
    if not board:
        # Try the middle first, then move the first word if necessary.
        for row in (4, 2, 6, 0, 8):
            yield row, (9 - len(answer)) // 2, "across"
        return

    for (row, col), letter in board.items():
        for i, char in enumerate(answer):
            if letter == char:
                yield row, col - i, "across"
                yield row - i, col, "down"


def fits(board: dict, answer: str, path: list, direction: str) -> bool:
    dr, dc = DIRECTIONS[direction]
    first_row, first_col = path[0]
    last_row, last_col = path[-1]
    if min(first_row, first_col) < 0 or max(last_row, last_col) >= 9:
        return False
    if (first_row - dr, first_col - dc) in board or (last_row + dr, last_col + dc) in board:
        return False

    for (row, col), letter in zip(path, answer):
        if (row, col) in board:
            if board[row, col] != letter:
                return False
            # At a crossing, check along the word. At a new cell, check its sides.
            dy, dx = dr, dc
        else:
            dy, dx = dc, dr
        if (row - dy, col - dx) in board or (row + dy, col + dx) in board:
            return False
    return True


def build(candidates: list) -> tuple:
    budget = 0

    def search(board, placed, remaining):
        nonlocal budget
        if len(placed) == 8:
            return board, placed
        topics = [word["topic"] for word in placed]
        for word in sorted(remaining, key=lambda w: topics.count(w["topic"])):
            if topics.count(word["topic"]) >= 3:
                continue
            answer = word["answer"]
            for row, col, direction in starts(board, answer):
                if not placed:
                    budget = 150
                if budget <= 0:
                    return None
                path = cells(row, col, direction, len(answer))
                if not fits(board, answer, path, direction):
                    continue

                budget -= 1
                new_board = board.copy()
                new_board.update(zip(path, answer))
                entry = dict(word, row=row + 1, col=col + 1, direction=direction)
                unused = [w for w in remaining if w["answer"] != answer
                          and w["source"]["url"] != word["source"]["url"]]
                result = search(new_board, placed + [entry], unused)
                if result:
                    return result
                # A failed branch leaves board untouched, so we can try the next match.

    if len({w["source"]["url"] for w in candidates}) < 8:
        raise ValueError("Need candidates from at least eight articles for this layout")
    result = search({}, [], candidates)
    if not result:
        raise ValueError("No eight-word layout found within the search limit")
    board, words = result
    grid = ["".join(board.get((r, c), "#") for c in range(9)) for r in range(9)]
    words.sort(key=lambda w: (w["row"], w["col"], w["direction"]))
    numbers = {}
    for word in words:
        start = word["row"], word["col"]
        if start not in numbers:
            numbers[start] = len(numbers) + 1
        word["id"] = str(numbers[start]) + word["direction"][0].upper()
    return grid, words
