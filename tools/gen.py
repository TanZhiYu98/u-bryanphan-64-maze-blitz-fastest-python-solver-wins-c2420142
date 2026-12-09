from argparse import ArgumentParser
from collections import deque
import os
from pathlib import Path
from random import Random

if __package__:
    from .plain_bfs import plain_bfs
else:
    from plain_bfs import plain_bfs


KINDS = ('random', 'dense', 'rooms', 'open', 'pocket', 'cave',
         'serpentine', 'spiral', 'perfect', 'braided', 'edge')
DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def corridor(grid, spiral):
    height, width = len(grid), len(grid[0])
    if not spiral:
        path = []
        for row in range(0, height, 2):
            across = range(width) if row % 4 == 0 else range(width - 1, -1, -1)
            path.extend((row, col) for col in across)
            if row + 2 < height:
                path.append((row + 1, path[-1][1]))
        return path

    row = col = heading = 0
    path = [(0, 0)]
    visited = {(0, 0)}
    while True:
        for turn in (heading, (heading + 1) % 4):
            dr, dc = DIRECTIONS[turn]
            r, c = row + dr, col + dc
            if (0 <= r < height and 0 <= c < width and (r, c) not in visited
                    and all((r + vr, c + vc) not in visited or (r + vr, c + vc) == (row, col)
                            for vr, vc in DIRECTIONS)):
                row, col, heading = r, c, turn
                visited.add((r, c))
                path.append((r, c))
                break
        else:
            return path


def carve_tree(grid, rng, braided):
    height, width = len(grid), len(grid[0])
    trail = [(0, 0)]
    grid[0][0] = '.'
    while trail:
        row, col = trail[-1]
        choices = []
        for dr, dc in DIRECTIONS:
            r, c = row + 2 * dr, col + 2 * dc
            if 0 <= r < height and 0 <= c < width and grid[r][c] == '#':
                choices.append((r, c))
        if choices:
            r, c = rng.choice(choices)
            grid[(r + row) // 2][(c + col) // 2] = '.'
            grid[r][c] = '.'
            trail.append((r, c))
        else:
            trail.pop()
    if braided:
        for row in range(0, height - 1):
            for col in range((row + 1) % 2, width - 1, 2):
                if grid[row][col] == '#' and rng.random() < 0.05:
                    grid[row][col] = '.'


def fill_rooms(grid, rng):
    height, width = len(grid), len(grid[0])
    for row in range(6, height - 1, 7):
        grid[row][:] = ['#'] * width
        for left in range(0, width, 8):
            grid[row][rng.randrange(left, min(left + 7, width))] = '.'
    for col in range(7, width - 1, 8):
        for top in range(0, height, 7):
            bottom = min(top + 6, height)
            for row in range(top, bottom):
                grid[row][col] = '#'
            grid[rng.randrange(top, bottom)][col] = '.'
        for row in range(6, height - 1, 7):
            grid[row][col] = '#'


def endpoint_at(grid, start, target):
    queue = deque([(start, 0)])
    visited = {start}
    while queue:
        (row, col), steps = queue.popleft()
        if steps == target:
            return row, col
        for dr, dc in DIRECTIONS:
            r, c = row + dr, col + dc
            cell = r, c
            if (0 <= r < len(grid) and 0 <= c < len(grid[0])
                    and grid[r][c] == '.' and cell not in visited):
                visited.add(cell)
                queue.append((cell, steps + 1))
    return None


def make(kind, rows, cols, rng):
    if kind in ('serpentine', 'spiral', 'perfect', 'braided', 'braided-398'):
        grid = [['#'] * cols for _ in range(rows)]
    else:
        grid = [['.'] * cols for _ in range(rows)]

    if kind in ('serpentine', 'spiral'):
        path = corridor(grid, kind == 'spiral')
        for row, col in path:
            grid[row][col] = '.'
        last = min(len(path) - 1, 4039)
        start, end = path[0], path[rng.randint(min(170, last), last)]
    elif kind in ('perfect', 'braided', 'braided-398'):
        carve_tree(grid, rng, kind != 'perfect')
        open_cells = [(r, c) for r, line in enumerate(grid) for c, cell in enumerate(line) if cell == '.']
        if len(open_cells) == 1:
            grid[0][1] = '.'
            open_cells.append((0, 1))
        start, end = rng.sample(open_cells, 2)
        if kind == 'braided-398':
            end = endpoint_at(grid, start, 398)
            while end is None:
                start = rng.choice(open_cells)
                end = endpoint_at(grid, start, 398)
    elif kind == 'pocket':
        start = rng.randrange(rows), rng.randrange(cols)
        end = rng.choice([(r, c) for r in range(rows) for c in range(cols)
                          if abs(r - start[0]) + abs(c - start[1]) >= 2])
        for dr, dc in DIRECTIONS:
            r, c = start[0] + dr, start[1] + dc
            if 0 <= r < rows and 0 <= c < cols:
                grid[r][c] = '#'
        if rng.randrange(2):
            start, end = end, start
    elif kind == 'reachable-pocket':
        start = 0, 0
        end = rows - 1, rng.randint(max(0, 77 - rows), min(cols - 1, 138 - rows))
        grid[-1][0] = '#'
    else:
        if kind == 'rooms':
            fill_rooms(grid, rng)
        else:
            density = {'random': 0.20, 'dense': 0.39, 'open': 0.015, 'cave': 0.075, 'edge': 0.25}[kind]
            for row, line in enumerate(grid):
                for col in range(cols):
                    rim = min(row, col, rows - 1 - row, cols - 1 - col)
                    chance = 0.80 if kind == 'cave' and rim < 2 else density
                    if rng.random() < chance:
                        line[col] = '#'
        open_cells = [(r, c) for r, line in enumerate(grid) for c, cell in enumerate(line) if cell == '.']
        if kind == 'edge':
            start, end = (0, cols - 1), (rows - 1, 0)
        elif len(open_cells) < 2:
            start, end = (0, 0), (rows - 1, cols - 1)
        else:
            start, end = rng.sample(open_cells, 2)

    grid[start[0]][start[1]] = 'S'
    grid[end[0]][end[1]] = 'E'
    return f'{rows} {cols}\n' + ''.join(''.join(line) + '\n' for line in grid)


def write_test(path, kinds, seed, max_cells=250_000, prefix=()):
    rng = Random(seed)
    fixed_cells = sum(int(rows) * int(cols) for rows, cols in (block.split()[:2] for block in prefix))
    if fixed_cells + sum(low * low for _, low, _ in kinds) > max_cells:
        raise ValueError('cell limit is too small for this batch')
    while True:
        sizes = [(rng.randint(low, high), rng.randint(low, high)) for _, low, high in kinds]
        if fixed_cells + sum(rows * cols for rows, cols in sizes) <= max_cells:
            break
    blocks = list(prefix)
    blocks.extend(make(kind, rows, cols, rng) for (kind, _, _), (rows, cols) in zip(kinds, sizes))
    text = f'{len(blocks)}\n' + ''.join(blocks)
    path.write_text(text, encoding='ascii')
    path.with_suffix('.out').write_text(''.join(f'{answer}\n' for answer in plain_bfs(text)), encoding='ascii')


def generate(directory):
    shapes = (
        ('01-small', 49, 2, 40, KINDS),
        ('02-random', 64, 30, 60, ('random',)),
        ('03-mixed', 64, 2, 70, KINDS),
        ('04-dense', 37, 40, 120, ('dense',)),
        ('05-mixed', 31, 4, 118, KINDS),
        ('06-rooms', 29, 41, 119, ('rooms',)),
        ('07-open', 19, 81, 120, ('open',)),
        ('08-pockets', 26, 60, 120, ('pocket',) * 23 + ('reachable-pocket',) * 3),
        ('09-caves', 19, 60, 120, ('cave',)),
        ('10-corridors', 39, 30, 117, ('serpentine', 'spiral')),
        ('11-perfect-braided', 31, 60, 120, ('perfect', 'braided')),
        ('12-braided', 1, 120, 120, ('braided-398',)),
    )
    directory.mkdir(parents=True, exist_ok=True)
    for index, (name, count, low, high, kinds) in enumerate(shapes):
        batch = [(kinds[i % len(kinds)], low, high) for i in range(count)]
        write_test(directory / f'{name}.in', batch, 7300 + index, prefix=edge_examples() if index == 0 else ())


def edge_examples():
    default_kit = Path(__file__).resolve().parents[2] / 'kit' / (
        'u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit')
    kit = Path(os.environ.get('KIT', default_kit))
    words = iter((kit / 'examples/input/ex2-edges.in').read_text(encoding='ascii').split())
    blocks = []
    for _ in range(int(next(words))):
        rows, cols = int(next(words)), int(next(words))
        grid = [next(words)[::-1] for _ in range(rows)]
        blocks.append(f'{rows} {cols}\n' + '\n'.join(reversed(grid)) + '\n')
    return blocks


if __name__ == '__main__':
    parser = ArgumentParser(description='Generate twelve synthetic maze batches and their oracle answers.')
    parser.add_argument('directory', type=Path)
    generate(parser.parse_args().directory)
