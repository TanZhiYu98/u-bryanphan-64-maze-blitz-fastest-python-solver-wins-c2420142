import os


CELL_MARKS = bytes.maketrans(b'.SE#\n', b'\x01\x01\x01\x00\x00')
BIT_MARKS = bytes.maketrans(b'.SE#\n', b'11100')
BUDGET_A = 300
BUDGET_B = 4800
SMALLER_FRONTIER = False


def parse(data):
    end = data.index(b'\n')
    count = int(data[:end])
    offset = end + 1
    mazes = []
    for _ in range(count):
        end = data.index(b'\n', offset)
        rows, columns = map(int, data[offset:end].split())
        stride = columns + 1
        offset = end + 1 + rows * stride
        grid = data[end + 1:offset]
        mazes.append((grid, stride, grid.index(b'S'), grid.index(b'E')))
    return mazes


def solve_cells(grid, stride, start, end):
    # The original LF column blocks horizontal wrap. Padding blocks vertical wrap.
    padding = bytes(stride + 1)
    marks = bytearray(padding + grid.translate(CELL_MARKS) + padding)
    left = [start + len(padding)]
    right = [end + len(padding)]
    mine, theirs = 2, 3
    marks[left[0]], marks[right[0]] = mine, theirs
    distance = 0

    while left and right:
        if len(left) > len(right):
            left, right = right, left
            mine, theirs = theirs, mine
        distance += 1
        following = []
        append = following.append
        for cell in left:
            neighbor = cell - 1
            mark = marks[neighbor]
            if mark == 1:
                marks[neighbor] = mine
                append(neighbor)
            elif mark == theirs:
                return distance

            neighbor = cell + 1
            mark = marks[neighbor]
            if mark == 1:
                marks[neighbor] = mine
                append(neighbor)
            elif mark == theirs:
                return distance

            neighbor = cell - stride
            mark = marks[neighbor]
            if mark == 1:
                marks[neighbor] = mine
                append(neighbor)
            elif mark == theirs:
                return distance

            neighbor = cell + stride
            mark = marks[neighbor]
            if mark == 1:
                marks[neighbor] = mine
                append(neighbor)
            elif mark == theirs:
                return distance
        left = following
    return -1


def solve_bits(grid, stride, start, end, budget=None):
    size = len(grid)
    open_cells = int(grid.translate(BIT_MARKS), 2)
    if budget is None:
        # A shortest path never requires more layers than there are cells.
        budget = size if BUDGET_A is None else 8 + open_cells.bit_count() * BUDGET_A // (size + BUDGET_B)

    active = 1 << (size - 1 - start)
    opposite = 1 << (size - 1 - end)
    remaining = open_cells ^ active ^ opposite
    smaller_frontier = SMALLER_FRONTIER
    for distance in range(1, budget + 1):
        if smaller_frontier and active.bit_count() > opposite.bit_count():
            active, opposite = opposite, active
        neighbors = (active >> stride) | (active << stride) | (active >> 1) | (active << 1)
        # Both sides have settled complete layers. The first contact is between frontiers.
        if neighbors & opposite:
            return distance
        active = neighbors & remaining
        if not active:
            return -1
        remaining ^= active
        if not smaller_frontier:
            active, opposite = opposite, active
    return None


def solve_maze(grid, stride, start, end):
    if BUDGET_A != 0:
        answer = solve_bits(grid, stride, start, end)
        if answer is not None:
            return answer
    return solve_cells(grid, stride, start, end)


def run(in_dir, out_dir):
    name, = os.listdir(in_dir)
    with open(os.path.join(in_dir, name), 'rb') as source:
        mazes = parse(source.read())
    answers = (str(solve_maze(*maze)) for maze in mazes)
    with open(os.path.join(out_dir, name[:-3] + '.out'), 'wb') as target:
        target.write(('\n'.join(answers) + '\n').encode('ascii'))


if __name__ == '__main__':
    run('/input', '/output')
