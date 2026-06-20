import random
import copy

#pre-filled cells
DIFFICULTY_CLUES = {
    "Easy":   36,
    "Medium": 30,
    "Hard":   24,
    "Expert": 17,
}


def _is_valid(grid, row, col, num):
    """Check if placing `num` at (row, col) is valid."""
    if num in grid[row]:
        return False
    if num in [grid[r][col] for r in range(9)]:
        return False
    br, bc = (row // 3) * 3, (col // 3) * 3
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if grid[r][c] == num:
                return False
    return True


def _fill_grid(grid):
    """Fill an empty grid completely using backtracking + randomisation."""
    for row in range(9):
        for col in range(9):
            if grid[row][col] == 0:
                nums = list(range(1, 10))
                random.shuffle(nums)
                for num in nums:
                    if _is_valid(grid, row, col, num):
                        grid[row][col] = num
                        if _fill_grid(grid):
                            return True
                        grid[row][col] = 0
                return False
    return True


def _count_solutions(grid, limit=2):
    """Count solutions up to `limit` to verify uniqueness."""
    count = [0]

    def solve(g):
        if count[0] >= limit:
            return
        for r in range(9):
            for c in range(9):
                if g[r][c] == 0:
                    for n in range(1, 10):
                        if _is_valid(g, r, c, n):
                            g[r][c] = n
                            solve(g)
                            g[r][c] = 0
                    return
        count[0] += 1

    solve(copy.deepcopy(grid))
    return count[0]


def generate_puzzle(difficulty="Medium"):
    """
    Generate a puzzle at the given difficulty.
    Returns (puzzle, solution) where both are 9x9 lists.
    puzzle has 0s for empty cells.
    """
    solution = [[0] * 9 for _ in range(9)]
    _fill_grid(solution)

    puzzle = copy.deepcopy(solution)
    target_clues = DIFFICULTY_CLUES.get(difficulty, 30)
    cells_to_remove = 81 - target_clues

    positions = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(positions)

    removed = 0
    for (r, c) in positions:
        if removed >= cells_to_remove:
            break
        backup = puzzle[r][c]
        puzzle[r][c] = 0

        # For Expert difficulty skip uniqueness check (too slow for 17 clues)
        if difficulty == "Expert":
            removed += 1
        elif _count_solutions(puzzle) == 1:
            removed += 1
        else:
            puzzle[r][c] = backup  # Restore if not unique

    return puzzle, solution


def get_empty_cells(puzzle):
    """Return list of (row, col) for all empty cells."""
    return [(r, c) for r in range(9) for c in range(9) if puzzle[r][c] == 0]
