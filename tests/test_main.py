import os
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import main
from tools.gen import KINDS, make
from tools.plain_bfs import plain_bfs


KIT = Path(os.environ.get('KIT', Path(__file__).resolve().parents[2] / 'kit' /
                         'u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit'))


def run_case(data, name='case'):
    with TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / 'work') as folder:
        incoming = Path(folder) / 'in'
        outgoing = Path(folder) / 'out'
        incoming.mkdir()
        outgoing.mkdir()
        (incoming / f'{name}.in').write_bytes(data)
        main.run(incoming, outgoing)
        return (outgoing / f'{name}.out').read_bytes()


class MazeTests(unittest.TestCase):
    def test_examples(self):
        for name in ('ex1-brief', 'ex2-edges', 'p1-practice'):
            with self.subTest(name=name):
                data = (KIT / 'examples/input' / f'{name}.in').read_bytes()
                expected = (KIT / 'examples/reference' / f'{name}.out').read_bytes()
                self.assertEqual(run_case(data, name), expected)

    def test_brief(self):
        self.assertEqual(run_case(b'2\n4 5\nS.#..\n..#..\n.#..E\n.....\n3 3\nS#E\n###\n...\n'), b'8\n-1\n')

    def test_adjacent(self):
        self.assertEqual(run_case(b'1\n2 2\nSE\n..\n'), b'1\n')

    def test_diagonal_only(self):
        self.assertEqual(run_case(b'1\n2 2\nS#\n#E\n'), b'-1\n')

    def test_no_wrap_rows(self):
        self.assertEqual(run_case(b'1\n2 3\n..S\nE##\n'), b'3\n')

    def test_no_wrap_cols(self):
        self.assertEqual(run_case(b'1\n2 4\nS#.E\n.#..\n'), b'-1\n')

    def test_not_square(self):
        self.assertEqual(run_case(b'1\n2 5\nS....\n####E\n'), b'5\n')

    def test_no_trailing_newline(self):
        self.assertEqual(run_case(b'1\n2 3\n..S\nE##'), b'3\n')

    def test_long_corridor(self):
        section = ['.' * 120, '#' * 119 + '.', '.' * 120, '.' + '#' * 119]
        grid = section * 30
        grid[0] = 'S' + grid[0][1:]
        grid[-1] = 'E' + grid[-1][1:]
        data = '1\n120 120\n' + '\n'.join(grid) + '\n'
        expected, = plain_bfs(data)
        self.assertGreater(expected, 1000)
        self.assertEqual(run_case(data.encode()), f'{expected}\n'.encode())

    def test_randomized_oracle(self):
        rng = Random(12345)
        for index in range(400):
            kind = KINDS[index % len(KINDS)]
            with self.subTest(index=index, kind=kind):
                text = '1\n' + make(kind, rng.randint(2, 120), rng.randint(2, 120), rng)
                expected, = plain_bfs(text)
                maze, = main.parse(text.encode())
                self.assertEqual(main.solve_cells(*maze), expected)
                self.assertEqual(main.solve_bits(*maze, budget=10**9), expected)
                self.assertEqual(main.solve_maze(*maze), expected)
                self.assertIsNone(main.solve_bits(*maze, budget=0))
                with patch.object(main, 'BUDGET_A', 0):
                    self.assertEqual(main.solve_maze(*maze), expected)

    def test_budget_exhaustion(self):
        maze, = main.parse(b'1\n2 5\nS....\n####E\n')
        self.assertIsNone(main.solve_bits(*maze, budget=4))
        self.assertEqual(main.solve_bits(*maze, budget=5), 5)

    def test_no_wrap_bits(self):
        mazes = main.parse(b'2\n2 3\n..S\nE##\n2 4\nS#.E\n.#..\n')
        self.assertEqual([main.solve_bits(*maze, budget=100) for maze in mazes], [3, -1])

    def test_deterministic(self):
        for path in sorted((KIT / 'examples/input').glob('*.in')):
            with self.subTest(name=path.stem):
                data = path.read_bytes()
                self.assertEqual(run_case(data, path.stem), run_case(data, path.stem))
