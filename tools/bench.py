from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from resource import RUSAGE_CHILDREN, getrusage
from statistics import median
from subprocess import DEVNULL, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns
import unittest


ROOT = Path(__file__).resolve().parents[1]
DRIVER = '''
import sys
sys.path.insert(0, sys.argv[1])
import main
if len(sys.argv) > 4:
    a, b, selection = sys.argv[4:]
    main.BUDGET_A = None if a == 'inf' else int(a)
    main.BUDGET_B = int(b)
    main.SMALLER_FRONTIER = selection == 'smaller'
main.run(sys.argv[2], sys.argv[3])
'''


def reference(path):
    local = path.with_suffix('.out')
    return local if local.is_file() else path.parent.parent / 'reference' / local.name


def verify(output, expected):
    if output.read_bytes() != expected:
        raise ValueError(f'{output.name} differs from its reference')


def child_cpu_us():
    usage = getrusage(RUSAGE_CHILDREN)
    return round((usage.ru_utime + usage.ru_stime) * 1_000_000)


def timed(command):
    cpu = child_cpu_us()
    start = perf_counter_ns()
    run(command, check=True, stdin=DEVNULL, timeout=0.75)
    return child_cpu_us() - cpu, perf_counter_ns() - start


def benchmark(paths, reps, entry, candidate):
    if entry.name != 'main.py':
        raise ValueError('--entry must point to a main.py entrypoint')
    python = [sys.executable, '-B', '-c']
    print('case entry_cpu_ms null_cpu_ms net_cpu_ms max_wall_ms', flush=True)
    total = 0
    with TemporaryDirectory(dir=ROOT / 'work') as scratch:
        incoming, outgoing = Path(scratch) / 'in', Path(scratch) / 'out'
        incoming.mkdir()
        outgoing.mkdir()
        command = python + [DRIVER, str(entry.resolve().parent), str(incoming), str(outgoing), *candidate]
        for path in paths:
            expected = reference(path).read_bytes()
            mounted = incoming / path.name
            mounted.write_bytes(path.read_bytes())
            output = outgoing / path.with_suffix('.out').name
            samples = []
            controls = []
            walls = []
            timed(command)
            verify(output, expected)
            output.unlink()
            timed(python + ['pass'])
            for index in range(reps):
                if index % 2:
                    controls.append(timed(python + ['pass'])[0])
                cpu, wall = timed(command)
                samples.append(cpu)
                walls.append(wall)
                if not index % 2:
                    controls.append(timed(python + ['pass'])[0])
                verify(output, expected)
                output.unlink()
            entry_us, null_us = median(samples), median(controls)
            total += entry_us - null_us
            print(f'{path.stem} {entry_us / 1000:.4f} {null_us / 1000:.4f} '
                  f'{(entry_us - null_us) / 1000:.4f} {max(walls) / 1_000_000:.6f}', flush=True)
            mounted.unlink()
    print(f'sum_net_cpu_ms {total / 1000:.4f}', flush=True)


def sweep(paths, reps):
    sys.path.insert(0, str(ROOT))
    import main

    datasets = [(path.read_bytes(), reference(path).read_bytes()) for path in paths]
    candidates = [(0, 1200, True)]
    candidates.extend(product((150, 300, 600, 1200), (300, 1200, 4800), (True, False)))
    # B only affects the finite nonzero budgets.
    candidates.extend([(None, 1200, True), (None, 1200, False)])
    print('A B frontier sum_cpu_ms min_cpu_ms max_cpu_ms tests', flush=True)
    with TemporaryDirectory(dir=ROOT / 'work') as scratch:
        incoming, outgoing = Path(scratch) / 'in', Path(scratch) / 'out'
        incoming.mkdir()
        outgoing.mkdir()
        source, output = incoming / 'case.in', outgoing / 'case.out'
        for a, b, smaller in candidates:
            main.BUDGET_A, main.BUDGET_B, main.SMALLER_FRONTIER = a, b, smaller
            suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
            result = unittest.TestResult()
            suite.run(result)
            if not result.wasSuccessful():
                for test, detail in result.failures + result.errors:
                    print(test, detail, file=sys.stderr)
                raise SystemExit(1)
            totals = []
            for repetition in range(reps + 1):
                elapsed = 0
                for data, expected in datasets:
                    source.write_bytes(data)
                    start = process_time_ns()
                    main.run(incoming, outgoing)
                    elapsed += process_time_ns() - start
                    verify(output, expected)
                    output.unlink()
                if repetition:
                    totals.append(elapsed)
            mode = 'smaller' if smaller else 'alternate'
            print(f'{a if a is not None else "inf"} {b} {mode} {median(totals) / 1_000_000:.6f} '
                  f'{min(totals) / 1_000_000:.6f} {max(totals) / 1_000_000:.6f} '
                  f'{result.testsRun}/{result.testsRun}', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description='Measure file-based maze solves and check every output.')
    parser.add_argument('inputs', nargs='+', type=Path)
    parser.add_argument('--reps', type=int, default=20)
    parser.add_argument('--entry', type=Path, default=ROOT / 'main.py')
    parser.add_argument('--candidate', nargs=3, default=[], metavar=('A', 'B', 'FRONTIER'))
    parser.add_argument('--sweep', action='store_true')
    args = parser.parse_args()
    if args.reps < 1:
        parser.error('--reps must be positive')
    if args.sweep:
        sweep(args.inputs, args.reps)
    else:
        benchmark(args.inputs, args.reps, args.entry, args.candidate)
