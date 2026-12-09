# 64-Maze Blitz solver

[![make.fun competition](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)][competition]
[![make.fun rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/TanZhiYu98/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/rank.svg)][competition]
[![make.fun reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/TanZhiYu98/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/reward.svg)][competition]

`main.py` reads the single `/input/<id>.in` file and writes `/output/<id>.out`. Each answer is the minimum number of four-directional steps from `S` to `E`, or `-1` if the exit is unreachable.

The solver uses bidirectional breadth-first search. It expands whole frontiers with Python integer bit operations while it has layers left in its deterministic budget. A bidirectional search over individual cells handles mazes that exhaust the budget.

Run the tests with Python 3.13. The suite reads the public examples from the sibling `../kit` directory by default. Set `KIT` to use another kit location.

```sh
python3.13 -B -m unittest discover -s tests -v
```

See [benchmark results](work/bench.md) for the tuning sweep and commands to reproduce it.

[competition]: https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142
