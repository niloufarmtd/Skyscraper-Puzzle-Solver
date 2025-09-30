import tkinter as tk
import argparse
from collections import deque

from map_reader import map_reader
from graphics import SkyscraperPuzzleGUI
from CSP import CSP
from Solver import Solver


def longest_increasing_sequence(arr):
    """Find the length of the longest increasing sequence starting from the beginning."""
    length = 1
    max_val = arr[0]
    for i in range(1, len(arr)):
        if arr[i] > max_val:
            length += 1
            max_val = arr[i]
    return length


# Constraint functions
def inequality(*args):
    """Ensure all arguments are different."""
    for i in range(len(args)):
        for j in range(i + 1, len(args)):
            if args[i] == args[j]:
                return False
    return True

def visibility(*args, clues, direction):
    if direction == 'left' or direction == 'down':
        seq = args
    else: 
        seq = args[::-1]

    visible = 0
    max_height = 0
    for height in seq:
        if height > max_height:
            visible += 1
            max_height = height
    return (visible == clues)

# Main part of the code to run the GUI
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Skyscraper Puzzle Solver")

    parser.add_argument(
        "-m",
        "--map",
        type=int,
        choices=[i for i in range(3, 100)],
        help="Map must be less than 100 and greater than 2",
    )
    parser.add_argument(
        "-lcv",
        "--lcv",
        action="store_true",
        help="Enable least constraining value (LCV) as an order-type optimizer"
    )
    parser.add_argument(
        "-mrv",
        "--mrv",
        action="store_true",
        help="Enable minimum remaining values (MRV) as an order-type optimizer"
    )
    parser.add_argument(
        "-MAC",
        "--maintaining_arc_consistency",
        action="store_true",
        help="Enable arc consistency as a mechanism to eliminate the domain of variables achieving an optimized solution"
    )

    args = parser.parse_args()
    clues = map_reader(args.map)  # clues= [top, bottom, left, right]
    n_of_grid = len(clues[0])


    """ You should implement your model building here """
    csp = CSP()

    for i in range(n_of_grid):
        for j in range(n_of_grid):
            variable = f"C{i}{j}"
            csp.add_variable(variable, range(1, n_of_grid + 1))

    print("Variables and initial domains:")
    for variable, domain in csp.variables.items():
        print(f"{variable}: {domain}")

    # adding the inequality constraints
    for i in range(n_of_grid):
        # inequality constraint for row i
        csp.add_constraint(inequality, [f"C{i}{j}" for j in range(n_of_grid)])

        # inequality constraint for column i
        csp.add_constraint(inequality, [f"C{j}{i}" for j in range(n_of_grid)])

    top, bottom, left, right = clues

    # constraints for visibility of skyscrapers for row i
    for i in range(n_of_grid):
        # left constraint
        def see_from_left(*args, clues=left[i]):
            return visibility(*args, clues=clues, direction='left')
        
        # right constraint
        def see_from_right(*args, clues=right[i]):
            return visibility(*args, clues=clues, direction='right')
        
        csp.add_constraint(see_from_left, [f"C{i}{j}" for j in range(n_of_grid)])
        csp.add_constraint(see_from_right, [f"C{i}{j}" for j in range(n_of_grid)])

    # constraints for visibility of skyscrapers for column i
    for i in range(n_of_grid):
        # top constraint function
        def see_from_top(*args, clues=top[i]):
            return visibility(*args, clues=clues, direction='down')
        
        # bottom constraint function
        def see_from_bottom(*args, clues=bottom[i]):
            return visibility(*args, clues=clues, direction='up')
        
        csp.add_constraint(see_from_top, [f"C{j}{i}" for j in range(n_of_grid)])
        csp.add_constraint(see_from_bottom, [f"C{j}{i}" for j in range(n_of_grid)])

    root = tk.Tk()
    root.title("Skyscraper Puzzle")

    # Center the window
    window_width, window_height = 600, 700
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    position_top = int(screen_height / 2 - window_height / 2)
    position_right = int(screen_width / 2 - window_width / 2)
    root.geometry(f"{window_width}x{window_height}+{position_right}+{position_top}")

    solver = Solver(csp, args.lcv, args.mrv, args.maintaining_arc_consistency)

    puzzle = SkyscraperPuzzleGUI(root, n_of_grid, solver)

    # Adding clues to the GUI
    for j in range(1, n_of_grid + 1):
        puzzle.add_clue(0, j, clues[0][j - 1], "down")  # Top clue pointing down
        puzzle.add_clue(n_of_grid + 1, j, clues[1][j - 1], "up")  # Bottom clue pointing up
    for i in range(1, n_of_grid + 1):
        puzzle.add_clue(i, 0, clues[2][i - 1], "right")  # Left clue pointing right
        puzzle.add_clue(i, n_of_grid + 1, clues[3][i - 1], "left")  # Right clue pointing left

    root.mainloop()