from collections import deque


def distance(grid, height, width):
    start = next((row, line.index('S')) for row, line in enumerate(grid) if 'S' in line)
    pending = deque([(start, 0)])
    seen = {start}
    while pending:
        (row, col), steps = pending.popleft()
        if grid[row][col] == 'E':
            return steps
        for cell in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
            r, c = cell
            if 0 <= r < height and 0 <= c < width and grid[r][c] != '#' and cell not in seen:
                seen.add(cell)
                pending.append((cell, steps + 1))
    return -1


def plain_bfs(text):
    words = iter(text.split())
    answers = []
    for _ in range(int(next(words))):
        height, width = int(next(words)), int(next(words))
        grid = [next(words) for _ in range(height)]
        answers.append(distance(grid, height, width))
    return answers
