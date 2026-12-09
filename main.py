import os


CELL_MARKS = bytes.maketrans(b'.SE#\n', b'\x01\x01\x01\x00\x00')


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


def solve_maze(grid, stride, start, end):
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
