import copy
import time
import math
import random

def _peers(r, c):
    """Return all cells that share a row, col, or box with (r,c)."""
    s = set()
    for cc in range(9):
        if cc != c: s.add((r, cc))
    for rr in range(9):
        if rr != r: s.add((rr, c))
    br, bc = (r // 3) * 3, (c // 3) * 3
    for rr in range(br, br + 3):
        for cc in range(bc, bc + 3):
            if (rr, cc) != (r, c): s.add((rr, cc))
    return s


def _valid_move(grid, r, c, num):
    if num in grid[r]: return False
    if num in [grid[rr][c] for rr in range(9)]: return False
    br, bc = (r // 3) * 3, (c // 3) * 3
    for rr in range(br, br + 3):
        for cc in range(bc, bc + 3):
            if grid[rr][cc] == num: return False
    return True


def _snapshot(grid):
    return [row[:] for row in grid]


#BACKTRACKING

def solve_backtracking(puzzle, max_steps=300):
    """Pure backtracking — no heuristics, no pruning."""
    grid = _snapshot(puzzle)
    stats = {'states': 0, 'backtracks': 0}
    steps = []
    step_interval = max(1, sum(row.count(0) for row in grid) // max_steps)

    def bt():
        # Find next empty cell (left-to-right, top-to-bottom)
        for r in range(9):
            for c in range(9):
                if grid[r][c] == 0:
                    for num in range(1, 10):
                        if _valid_move(grid, r, c, num):
                            grid[r][c] = num
                            stats['states'] += 1
                            if stats['states'] % step_interval == 0:
                                steps.append(_snapshot(grid))
                            if bt():
                                return True
                            grid[r][c] = 0
                            stats['backtracks'] += 1
                    return False
        return True

    t0 = time.perf_counter()
    solved = bt()
    elapsed = time.perf_counter() - t0

    steps.append(_snapshot(grid))  # final state
    return {
        'solved': solved,
        'grid': grid,
        'states': stats['states'],
        'backtracks': stats['backtracks'],
        'time': elapsed,
        'steps': steps,
        'name': 'Backtracking',
    }

#AC-3+MRV+DEGREE HEURISTIC


def _build_domains(grid):
    """Build candidate sets for every empty cell."""
    domains = {}
    for r in range(9):
        for c in range(9):
            if grid[r][c] == 0:
                cands = set(range(1, 10))
                for (pr, pc) in _peers(r, c):
                    cands.discard(grid[pr][pc])
                domains[(r, c)] = cands
            else:
                domains[(r, c)] = {grid[r][c]}
    return domains


def _ac3(domains, grid):
    """
    Apply AC-3 arc consistency.
    Returns False if a domain becomes empty (contradiction).
    """
    from collections import deque
    arcs = deque()
    for r in range(9):
        for c in range(9):
            if grid[r][c] == 0:
                for peer in _peers(r, c):
                    arcs.append(((r, c), peer))

    while arcs:
        (xi, xj) = arcs.popleft()
        if _revise(domains, xi, xj, grid):
            if len(domains[xi]) == 0:
                return False
            for xk in _peers(*xi):
                if xk != xj:
                    arcs.append((xk, xi))
    return True


def _revise(domains, xi, xj, grid):
    """Remove values from domains[xi] inconsistent with domains[xj]."""
    revised = False
    if grid[xj[0]][xj[1]] != 0:
        val = grid[xj[0]][xj[1]]
        if val in domains[xi] and len(domains[xi]) > 1:
            domains[xi].discard(val)
            revised = True
    return revised


def _select_mrv(domains, grid):
    """MRV: pick unassigned variable with fewest candidates; break tie with Degree."""
    min_len = 10
    best = None
    for (r, c), cands in domains.items():
        if grid[r][c] != 0:
            continue
        l = len(cands)
        if l < min_len:
            min_len = l
            best = (r, c)
        elif l == min_len and best is not None:
            # Degree heuristic: more unassigned peers = higher priority
            deg_new = sum(1 for p in _peers(r, c) if grid[p[0]][p[1]] == 0)
            deg_best = sum(1 for p in _peers(*best) if grid[p[0]][p[1]] == 0)
            if deg_new > deg_best:
                best = (r, c)
    return best


def solve_ac3_mrv(puzzle, max_steps=300):
    """AC-3 preprocessing + backtracking guided by MRV + Degree heuristics."""
    grid = _snapshot(puzzle)
    domains = _build_domains(grid)
    stats = {'states': 0, 'backtracks': 0}
    steps = []
    total_empty = sum(row.count(0) for row in grid)
    step_interval = max(1, total_empty // max_steps)

    # Initial AC-3 pass
    _ac3(domains, grid)

    def bt(doms):
        var = _select_mrv(doms, grid)
        if var is None:
            return True  # All assigned

        r, c = var
        for val in sorted(doms[(r, c)]):  # LCV-like: try ordered values
            if _valid_move(grid, r, c, val):
                grid[r][c] = val
                stats['states'] += 1
                if stats['states'] % step_interval == 0:
                    steps.append(_snapshot(grid))

                new_doms = copy.deepcopy(doms)
                new_doms[(r, c)] = {val}
                # Propagate
                for peer in _peers(r, c):
                    new_doms[peer].discard(val)

                if all(len(new_doms[k]) > 0 for k in new_doms):
                    if bt(new_doms):
                        return True

                grid[r][c] = 0
                stats['backtracks'] += 1

        return False

    t0 = time.perf_counter()
    solved = bt(domains)
    elapsed = time.perf_counter() - t0

    steps.append(_snapshot(grid))
    return {
        'solved': solved,
        'grid': grid,
        'states': stats['states'],
        'backtracks': stats['backtracks'],
        'time': elapsed,
        'steps': steps,
        'name': 'AC-3 + MRV',
    }

#FORWARD CHECKING


def solve_forward_checking(puzzle, max_steps=300):
    """Backtracking + forward checking: after each assignment prune peer domains."""
    grid = _snapshot(puzzle)
    domains = _build_domains(grid)
    stats = {'states': 0, 'backtracks': 0}
    steps = []
    total_empty = sum(row.count(0) for row in grid)
    step_interval = max(1, total_empty // max_steps)

    def fc(doms):
        # Find next empty (simple left-right scan)
        var = None
        for r in range(9):
            for c in range(9):
                if grid[r][c] == 0:
                    var = (r, c)
                    break
            if var:
                break

        if var is None:
            return True

        r, c = var
        for val in sorted(doms[(r, c)]):
            if _valid_move(grid, r, c, val):
                grid[r][c] = val
                stats['states'] += 1
                if stats['states'] % step_interval == 0:
                    steps.append(_snapshot(grid))

                # Forward check: prune domains of peers
                new_doms = copy.deepcopy(doms)
                new_doms[(r, c)] = {val}
                pruned_ok = True
                for peer in _peers(r, c):
                    if grid[peer[0]][peer[1]] == 0:
                        new_doms[peer].discard(val)
                        if len(new_doms[peer]) == 0:
                            pruned_ok = False
                            break

                if pruned_ok and fc(new_doms):
                    return True

                grid[r][c] = 0
                stats['backtracks'] += 1

        return False

    t0 = time.perf_counter()
    solved = fc(domains)
    elapsed = time.perf_counter() - t0

    steps.append(_snapshot(grid))
    return {
        'solved': solved,
        'grid': grid,
        'states': stats['states'],
        'backtracks': stats['backtracks'],
        'time': elapsed,
        'steps': steps,
        'name': 'Forward Checking',
    }

#SIMULATED ANNEALING


def _count_violations(grid):
    """Count total constraint violations (duplicate pairs across rows/cols/boxes)."""
    violations = 0
    for i in range(9):
        row = [grid[i][c] for c in range(9)]
        violations += 9 - len(set(row))
        col = [grid[r][i] for r in range(9)]
        violations += 9 - len(set(col))
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            box = [grid[br+dr][bc+dc] for dr in range(3) for dc in range(3)]
            violations += 9 - len(set(box))
    return violations


def solve_simulated_annealing(puzzle, max_steps=300):
    """
    Simulated Annealing local search.
    Start: complete grid (fixed cells kept, empty cells filled randomly per box).
    Move: swap two non-fixed cells within the same 3x3 box.
    """
    grid = _snapshot(puzzle)
    fixed = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
    steps = []
    stats = {'states': 0, 'backtracks': 0}

    # Build initial complete assignment (fill each box with missing digits)
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            present = {grid[br+dr][bc+dc] for dr in range(3) for dc in range(3)
                       if grid[br+dr][bc+dc] != 0}
            missing = list(set(range(1, 10)) - present)
            random.shuffle(missing)
            for dr in range(3):
                for dc in range(3):
                    if grid[br+dr][bc+dc] == 0:
                        grid[br+dr][bc+dc] = missing.pop()

    current_violations = _count_violations(grid)
    best_grid = _snapshot(grid)
    best_violations = current_violations

    T = 1.0
    T_min = 1e-4
    alpha = 0.9999
    iterations = 0
    max_iter = 200_000
    step_interval = max(1, max_iter // max_steps)

    t0 = time.perf_counter()

    while T > T_min and current_violations > 0 and iterations < max_iter:
        # Pick a random 3x3 box
        br = random.choice([0, 3, 6])
        bc = random.choice([0, 3, 6])
        box_cells = [(br+dr, bc+dc) for dr in range(3) for dc in range(3)
                     if (br+dr, bc+dc) not in fixed]

        if len(box_cells) < 2:
            T *= alpha
            iterations += 1
            continue

        # Swap two random non-fixed cells in the box
        c1, c2 = random.sample(box_cells, 2)
        grid[c1[0]][c1[1]], grid[c2[0]][c2[1]] = grid[c2[0]][c2[1]], grid[c1[0]][c1[1]]

        new_violations = _count_violations(grid)
        delta = new_violations - current_violations

        if delta <= 0 or random.random() < math.exp(-delta / T):
            current_violations = new_violations
            stats['states'] += 1
            if new_violations < best_violations:
                best_violations = new_violations
                best_grid = _snapshot(grid)
        else:
            # Revert swap
            grid[c1[0]][c1[1]], grid[c2[0]][c2[1]] = grid[c2[0]][c2[1]], grid[c1[0]][c1[1]]
            stats['backtracks'] += 1

        if iterations % step_interval == 0:
            steps.append(_snapshot(grid))

        T *= alpha
        iterations += 1

    elapsed = time.perf_counter() - t0
    solved = best_violations == 0

    steps.append(_snapshot(best_grid))
    return {
        'solved': solved,
        'grid': best_grid,
        'states': stats['states'],
        'backtracks': stats['backtracks'],
        'time': elapsed,
        'steps': steps,
        'name': 'Simulated Annealing',
        'violations': best_violations,
    }
