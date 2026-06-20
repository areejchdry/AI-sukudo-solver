import copy

def build_csp(puzzle):
    """
    Build a CSP from a puzzle grid.
    Returns a dict:
      {
        'variables': [(r,c), ...],
        'domains':   {(r,c): set(candidates)},
        'neighbors': {(r,c): set(peers)},
      }
    """
    variables = [(r, c) for r in range(9) for c in range(9)]

    domains = {}
    for r, c in variables:
        if puzzle[r][c] != 0:
            domains[(r, c)] = {puzzle[r][c]}
        else:
            domains[(r, c)] = set(range(1, 10))

    neighbors = {(r, c): set() for r, c in variables}
    for r, c in variables:
        # Row peers
        for cc in range(9):
            if cc != c:
                neighbors[(r, c)].add((r, cc))
        # Column peers
        for rr in range(9):
            if rr != r:
                neighbors[(r, c)].add((rr, c))
        # Box peers
        br, bc = (r // 3) * 3, (c // 3) * 3
        for rr in range(br, br + 3):
            for cc in range(bc, bc + 3):
                if (rr, cc) != (r, c):
                    neighbors[(r, c)].add((rr, cc))

    # Reduce initial domains using pre-filled values
    for r, c in variables:
        if puzzle[r][c] != 0:
            val = puzzle[r][c]
            for peer in neighbors[(r, c)]:
                domains[peer].discard(val)

    return {
        'variables': variables,
        'domains': domains,
        'neighbors': neighbors,
    }


def is_consistent(assignment, var, val, neighbors):
    """Check if assigning val to var is consistent with current assignment."""
    for peer in neighbors[var]:
        if peer in assignment and assignment[peer] == val:
            return False
    return True


def grid_to_assignment(puzzle):
    """Convert puzzle grid to partial assignment dict."""
    assignment = {}
    for r in range(9):
        for c in range(9):
            if puzzle[r][c] != 0:
                assignment[(r, c)] = puzzle[r][c]
    return assignment


def assignment_to_grid(assignment):
    """Convert assignment dict back to 9x9 grid."""
    grid = [[0] * 9 for _ in range(9)]
    for (r, c), val in assignment.items():
        grid[r][c] = val
    return grid
