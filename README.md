# AI Sudoku Solver & Evaluator
**CSC202 Artificial Intelligence — CCP Project**  
University of Engineering and Technology, New Campus, Lahore

## Quick Start

```bash
pip install pygame matplotlib
python3 main.py
```

## Project Structure

```
sudoku_solver/
├── main.py                    ← Run this
├── REPORT.md                  ← Full project report
├── README.md
└── modules/
    ├── puzzle_generator.py    ← Puzzle generation (4 difficulty levels)
    ├── csp_model.py           ← CSP formalisation
    ├── algorithms.py          ← 4 search algorithms
    └── performance.py         ← Metrics & charts
```

## Algorithms Implemented

| # | Algorithm | Type | CLO Coverage |
|---|-----------|------|-------------|
| 1 | Backtracking Search | Uninformed (DFS) | Uninformed Search |
| 2 | AC-3 + MRV + Degree | Informed Search | Informed Search |
| 3 | Forward Checking | Constraint Propagation | CSP |
| 4 | Simulated Annealing | Local Search | Local Search |

## GUI Screens

- **Home** — navigation
- **Solve Mode** — pick difficulty & algorithm, animate solving, view metrics
- **Dashboard** — run all combinations, view comparison charts
- **Adversarial** — two agents race on the same puzzle

## Requirements

- Python 3.8+
- pygame >= 2.0
- matplotlib >= 3.5
- numpy (installed with matplotlib)
