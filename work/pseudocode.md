# 64-Maze Blitz Solver Implementation Plan

> **For agentic workers (Stage 2, Codex):** Implement task by task, TDD, and commit after each task. Steps use checkbox (`- [ ]`) syntax. Write every line yourself. Do not copy kit files into the repo; tests read them from the kit path.

**Goal:** `main.py` (Python 3.13, stdlib only) reads `/input/<id>.in`, writes `/output/<id>.out`, one shortest-step count (or `-1`) per maze, in input order, using as little CPU as possible.

**Architecture:** Read the whole input as bytes once. Treat each maze's raw byte slice (rows plus their `\n`) as a flat grid of width `W = C + 1`. The `\n` column is a built-in wall, so a step left from column 0 or right from column C-1 hits a wall. The main solver is a **bidirectional bit-parallel BFS on Python big ints**: one bit per cell, and each layer costs about 10 C-level big-int ops. If a maze uses more layers than a budget (long corridors and spirals), the solver falls back to a **bidirectional per-cell BFS on a padded bytearray**. Both searches stop on the first meeting, and the meeting gives an exact distance (proof below).

**Tech Stack:** Python 3.13 stdlib only (`os`, `sys` are already loaded at start-up; import nothing else in `main.py`). Tests use `unittest`. Bench uses `subprocess` and `resource`.

**Spec:** the kit's `RULES.txt` and `competition.yaml`, read-only at
`KIT=/home/hatch/workspace/make-fun-automation/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/kit/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit`

## Global Constraints

- Entry: `main.py` at the repo root. It reads `/input/<id>.in`, which is the only file in `/input`. It writes `/output/<id>.out` with the same `<id>`. Stdin is closed and stdout is not read. Never read stdin, and never rely on print.
- Input: line 1 is `T` (1..64). Each maze is a line `R C` (rows first, then columns; 2 ≤ R, C ≤ 120), then R lines of exactly C chars from `.#SE`. Every line ends with LF. There are no blank lines and no CR.
- Output: exactly T lines, in input order, with no T header. Each line is a decimal integer ≥ 1, or `-1`. The kit treats a final LF as optional. Emit it to match all three reference files byte for byte.
- Moves are 4-directional only. There is no wrap-around and no diagonal move, and there is no step cap. `S` and `E` are open cells, distinct, one of each per maze.
- At most 250,000 cells per test. The cap is 0.75 s wall per test, Python start included, and graders run about 4× slower than a laptop. Practice-test compute must be well under the reference's: target < 25 ms of local CPU net of a null run on `p1-practice`.
- No threads, subprocesses, sleep, wall-clock reads, unseeded randomness, `eval`/`exec`, or dynamic import in `main.py`. The output must be byte-identical across runs.
- Repo ≤ 1 MiB, with no binary, compiled or native code. Keep `main.py` small and keep all work inside functions (fast local-variable lookups).

## Review Focus

1. **Row run-together / wrap:** a left step from column 0 must not land on the previous row's last cell, and shifting bits off the top or bottom of the grid must not wrap. This is pinned by `test_no_wrap_*` in Task 1 (cell BFS) and Task 2 (bitset).
2. **Meeting-distance off-by-one** in bidirectional search, for example when S is adjacent to E (answer 1) or when the meeting happens on an odd or even layer. This is pinned by the cross-check against a plain BFS in Task 2.
3. **Last maze dropped or input with no final LF:** the slice of the last row is one byte short. Compute `n = len(slice)` rather than assuming `R*W`. This is pinned by `test_no_trailing_newline` in Task 1.
4. **Fallback path correctness:** the budget must trip on serpentine and spiral mazes, and the cell BFS must agree with plain BFS. This is pinned by `test_fallback_forced` in Task 2 (budget forced to 0).
5. **Unreachable pockets:** the search must answer `-1` (not 0) and must end early when one side's frontier empties. This is pinned by the pocket cases in Task 2's generator cross-check.

---

## File Structure

| File | Responsibility |
|---|---|
| `main.py` | Entry: `parse`, `solve_bits`, `solve_cells`, `solve_maze`, `run(in_dir, out_dir)`, plus `if __name__ == "__main__": run("/input", "/output")` |
| `tests/test_main.py` | unittest: kit examples, edge cases, seeded cross-check against a plain BFS |
| `tools/gen.py` | Seeded generators for heavy synthetic tests (≤ 250k cells each), written to `work/gen/*.in` (git-ignored) |
| `tools/plain_bfs.py` | Slow, obviously-correct BFS over `(r, c)` pairs. Used as an oracle by tests and to write `.out` files for generated inputs |
| `tools/bench.py` | Times `main.py` and a do-nothing null entry on given `.in` files by child CPU time (`resource.getrusage(RUSAGE_CHILDREN)`) |
| `.gitignore` | `work/gen/`, `__pycache__/` |

Run tests from the repo root with `~/workspace/python313/python/bin/python3.13 -B -m unittest discover -s tests -v`. The local binary reports 3.13.18, and the kit pins the server to 3.13.17.

## Data Representation (shared by both solvers)

For each maze:
- `g = data[p : p + R*W]` as bytes, where `W = C + 1`. Use `n = len(g)` after slicing, which may be one less at EOF. Cell `(r, c)` is index `i = r*W + c`. Index `r*W + C` is `\n`, a wall.
- `s = g.find(b"S")`, `e = g.find(b"E")`.
- Neighbours of index `i` are `i-1, i+1, i-W, i+W`. The `\n` column blocks horizontal moves across row ends. Indices outside `[0, n)` are walls.

**Bitset form:** `TB = bytes.maketrans(b".SE#\n", b"11100")`, and `open_ = int(g.translate(TB), 2)`. `int(..., 2)` is linear time and is not subject to the 4300-digit limit. Char index `i` is bit `n-1-i`, so `sb = 1 << (n-1-s)` and `eb = 1 << (n-1-e)`. Shifts by `1` and `W` in both directions are the four moves. Bits shifted above bit `n-1` must be masked out by `& free`, because `free ⊆ open_` has no bits ≥ n. Bits shifted below 0 vanish.

**Cell form:** `TC = bytes.maketrans(b".SE#\n", b"\x01\x01\x01\x00\x00")`, and `cells = bytearray(PAD + g.translate(TC) + PAD)` with `PAD = bytes(W + 1)`. Index `i` becomes `i + W + 1`. Marks are `0` wall, `1` unvisited, `2` seen from S, `3` seen from E.

## Bidirectional Meeting Rule (both solvers)

Keep frontier A at depth `dA` and frontier B at depth `dB`. Each round expands the whole frontier of the smaller side (fewer cells; for the bitset solver, alternate or use `int.bit_count()`). While expanding A, if any neighbour of an A-frontier cell is already B-visited, return `dA + dB + 1` **immediately**.

This is exact. An A-frontier cell cannot touch a B cell of depth < dB without that meeting having been detected during B's expansion: B would have either marked the cell itself or hit it as already A-visited. So the first meeting always involves B's frontier, at depth dB. If either frontier becomes empty, return `-1`.

---

### Task 1: I/O, parsing, per-cell bidirectional BFS

**Files:** Create `main.py`, `tests/test_main.py`, `tools/plain_bfs.py`, `.gitignore`

**Interfaces:**
- Produces:
  - `parse(data: bytes) -> list[tuple[bytes, int, int, int]]`, where each tuple is `(g, W, s, e)` per maze, in order.
  - `solve_cells(g: bytes, W: int, s: int, e: int) -> int`
  - `solve_maze(g, W, s, e) -> int`, which calls `solve_cells` for now (Task 2 changes it).
  - `run(in_dir: str, out_dir: str) -> None`. It takes the single file name from `os.listdir(in_dir)`, uses `<id>` from its name minus `.in`, reads with `open(..., "rb").read()`, and writes `"\n".join(map(str, answers)) + "\n"` to `<out_dir>/<id>.out`.
  - `plain_bfs(text: str) -> list[int]` in `tools/plain_bfs.py`. It parses the full input text with `split`, runs a deque BFS over `(r, c)` with bounds checks, and is deliberately simple.

- [ ] **Step 1: Write failing tests** in `tests/test_main.py`. Use a `run_on(text) -> list[str]` helper that writes `text` to a temp dir as `x.in`, calls `main.run(tmp_in, tmp_out)`, and reads `x.out`. Read the kit from env `KIT` and fall back to the path above.
  ```python
  def test_examples(self):        # for each id in ex1-brief, ex2-edges, p1-practice
      # run main.run on KIT/examples/input/<id>.in → output lines == KIT/examples/reference/<id>.out lines
  def test_brief(self):           assert run_on("2\n4 5\nS.#..\n..#..\n.#..E\n.....\n3 3\nS#E\n###\n...\n") == ["8","-1"]
  def test_adjacent(self):        assert run_on("1\n2 2\nSE\n..\n") == ["1"]
  def test_diagonal_only(self):   assert run_on("1\n2 2\nS#\n#E\n") == ["-1"]
  def test_no_wrap_rows(self):    assert run_on("1\n2 3\n..S\nE##\n") == ["3"]   # run-together (width C) would give 1
  def test_no_wrap_cols(self):    assert run_on("1\n2 4\nS#.E\n.#..\n") == ["-1"] # wrap would give 1
  def test_not_square(self):      assert run_on("1\n2 5\nS....\n####E\n") == ["5"]
  def test_no_trailing_newline(self): assert run_on("1\n2 3\nS.E\n...") == ["2"]
  def test_long_corridor(self):   # 120x120 serpentine built in-test, answer == plain_bfs(text)[0] (>1000)
  ```
- [ ] **Step 2: Run the tests and verify they fail.** Run `python3 -m unittest discover -s tests -v`. Expected: ImportError / AttributeError on `main.run`.
- [ ] **Step 3: Implement `parse`, `solve_cells`, `solve_maze` and `run` in `main.py`.**
  - `parse` walks a position pointer:
    ```
    T = int up to first \n
    for each maze:
        R, C from the header line
        W = C + 1
        g = data[p : p + R*W]
        p += R*W
    ```
  - `solve_cells` uses the cell form and the meeting rule. For the inner loop, **unroll the four neighbours by hand** (no tuple per cell) and keep everything in locals:
    ```
    v = cells[q]
    if v == 1: cells[q] = mine; nxt.append(q)
    elif v == other: return dA + dB + 1
    ```
    Swap `(front, mine, d)` with `(otherfront, other, d)` so that the smaller frontier expands each round.
- [ ] **Step 4: Run the tests and verify they pass.** Run `python3 -m unittest discover -s tests -v`. Expected: all OK.
- [ ] **Step 5: Commit.** Run `git add main.py tests tools/plain_bfs.py .gitignore && git commit -m "feat: file I/O and bidirectional cell BFS"`.

### Task 2: Bit-parallel BFS with budgeted fallback

**Files:** Modify `main.py`. Create `tools/gen.py`. Test: `tests/test_main.py`.

**Interfaces:**
- Consumes: `parse`, `solve_cells`, `plain_bfs` (Task 1).
- Produces:
  - `solve_bits(g: bytes, W: int, s: int, e: int, budget: int) -> int | None`. It returns the answer, or `None` if it would exceed `budget` layers.
  - `solve_maze(g, W, s, e) -> int`, which returns `solve_bits(...)` when that is not `None`, else `solve_cells(...)`.
  - Module constants `BUDGET_A` and `BUDGET_B`. The budget is `open_cells * BUDGET_A // (n + BUDGET_B) + 8`, where `open_cells = open_.bit_count()`. Start with `BUDGET_A = 600` and `BUDGET_B = 1200`; Task 3 tunes them.
  - `gen.py`: `make(kind: str, R: int, C: int, rng: random.Random) -> str` (one maze block). Kinds are `random`, `dense` (wall p ≈ 0.40), `rooms`, `open`, `pocket` (S or E walled in), `cave`, `serpentine`, `spiral`, `perfect`, `braided`, `edge`. It also has `write_test(path, kinds, seed, max_cells=250_000)`.
- [ ] **Step 1: Write failing tests.**
  ```python
  def test_crosscheck_random(self):   # seed 12345; 400 mazes from gen.make over all kinds, sizes 2..120
      # for each: solve_maze(...) == plain_bfs answer; also solve_cells and solve_bits(budget=10**9) separately ==
  def test_fallback_forced(self):     # same mazes, solve_bits(budget=0) is None or correct; solve_maze still correct with BUDGET_A=0
  def test_no_wrap_bits(self):        # the Task 1 wrap/run-together mazes through solve_bits(budget=10**9)
  def test_deterministic(self):       # run main.run twice on p1-practice; outputs byte-equal
  ```
- [ ] **Step 2: Run the tests and verify they fail.** Expected: AttributeError `solve_bits`.
- [ ] **Step 3: Implement `solve_bits`.** It is not determined by the signature, so here is the core:
  ```
  free = open_ & ~sb & ~eb
  fa, fb, da, db = sb, eb, 0, 0
  for _ in range(budget):
      if fa.bit_count() > fb.bit_count(): swap (fa,da) <-> (fb,db)
      x = (fa << 1) | (fa >> 1) | (fa << W) | (fa >> W)
      if x & fb: return da + db + 1
      fa = x & free
      if not fa: return -1
      free ^= fa
      da += 1
  return None
  ```
  For speed, `bit_count` per layer is optional; plain alternation is also correct. Pick whichever Task 3 measures as faster. Then change `solve_maze` to try bits first.
- [ ] **Step 4: Run the tests and verify they pass.** Run `python3 -m unittest discover -s tests -v`. Expected: all OK, including the 400-maze cross-check.
- [ ] **Step 5: Commit.** Run `git add main.py tools/gen.py tests && git commit -m "feat: bit-parallel BFS with cell-BFS fallback"`.

### Task 3: Benchmark, tune, final gate

**Files:** Create `tools/bench.py`. Modify `main.py` constants only.

**Interfaces:**
- Consumes: `main.py`, `tools/gen.py`.
- Produces: `python3 tools/bench.py <file.in>... [--reps 20] [--entry main.py]`. For each file, it copies the input into a temp `in/`, runs `python3 <entry>` with `run(in, out)` paths injected through a tiny driver (`-c "import runpy,sys; ..."` is fine in tools; **not** in `main.py`), and prints the median child CPU ms for the entry, for a null entry (`pass`), and their difference. It also writes the `.out` files from `plain_bfs` beside the generated inputs to check correctness.

- [ ] **Step 1: Generate the heavy set.** Run `python3 tools/gen.py work/gen` to write 12 files mirroring the hidden list in RULES.txt §"The hidden tests": 64 small, 64 random 30–60, 64 mixed 2–70, 37 dense 40–120, 31 mixed 4–118, 29 rooms, 19 open 81–120, 26 pockets, 19 caves, 39 serpentine/spiral 30–117, 31 perfect/braided 60–120, and one 120×120 braided. Each file is ≤ 250,000 cells. Expected: 12 `.in` and 12 `.out` files.
- [ ] **Step 2: Measure.** Run `python3 tools/bench.py $KIT/examples/input/p1-practice.in work/gen/*.in`. Record the per-file net CPU ms in `work/bench.md`, verbatim from the output. Every output must match its `.out`.
- [ ] **Step 3: Tune.** Try `BUDGET_A` ∈ {0, 150, 300, 600, 1200, ∞} × `BUDGET_B` ∈ {300, 1200, 4800}, and bit_count vs alternation. Keep the setting with the lowest **sum** over the 13 files, and record the table in `work/bench.md`. `BUDGET_A = 0` (cells only) is the baseline against which bits must win. If bits never win, keep `BUDGET_A = 0` and say so.
- [ ] **Step 4: Final gate.** Run the full test suite, with all tests OK. Check that `du -sb --exclude=.git .` is < 1 MiB. Check that `grep -nE "^\s*(import|from) " main.py` shows only `os` (or nothing). Check that p1-practice net CPU is < 25 ms locally and that every generated file is < 40 ms. Record the numbers in `work/bench.md` without rounding up or down.
- [ ] **Step 5: Commit.** Run `git add tools/bench.py main.py work/bench.md && git commit -m "perf: tune bitset budget; bench results"`.
