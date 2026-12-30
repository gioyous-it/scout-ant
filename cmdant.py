
#!/usr/bin/env python3

import os
import sys
import time
import shutil
import argparse

# Scout Ant colours (RGB)
COLORS = [
    (255, 0, 0),      # Red
    (255, 255, 0),    # Yellow
    (0, 255, 0),      # Green
    (0, 100, 255),    # Blue
]

# Directions: Up, Right, Down, Left
DIRECTIONS = [
    (0, -1),
    (1, 0),
    (0, 1),
    (-1, 0),
]

# Rotations by destination state
ROTATIONS = [
    -1,  # Red: Left
    1,   # Yellow: Right
    0,   # Green: Straight
    2,   # Blue: Reverse
]

parser = argparse.ArgumentParser(description="Scout Ant TTY")
parser.add_argument("-s", "--speed", type=float, default=0.01,
                    help="Delay between frames in seconds")
parser.add_argument("-d", "--downsample", type=int, default=1,
                    help="Grid cells represented by one terminal pixel")
args = parser.parse_args()

if args.downsample < 1:
    parser.error("Downsample must be at least 1")

if not sys.stdout.isatty():
    sys.exit("Scout Ant requires a TTY terminal.")

# Sparse, unbounded grid
grid = {}

# Ant state
x, y = 0, 0
direction = 0

def get_cell(px, py):
    return grid.get((px, py), 0)

def step():
    global x, y, direction

    # Shift
    grid[(x, y)] = (get_cell(x, y) + 1) % 4

    # Step
    dx, dy = DIRECTIONS[direction]
    x += dx * args.downsample
    y += dy * args.downsample

    # Scout
    state = get_cell(x, y)

    # Turn
    direction = (direction + ROTATIONS[state]) % 4

def render():
    global x, y

    cols, rows = shutil.get_terminal_size((80, 24))
    width = max(1, cols - 1)
    height = max(1, rows - 1)

    output = ["\033[H"]

    for row in range(height):
        py = y + (row - height // 2) * args.downsample

        for col in range(width):
            px = x + (col - width // 2) * args.downsample

            state = get_cell(px, py)
            r, g, b = COLORS[state]

            if px == x and py == y:
                output.append(
                    f"\033[38;2;255;255;255m"
                    f"\033[48;2;{r};{g};{b}m@\033[0m"
                )
            else:
                output.append(
                    f"\033[48;2;{r};{g};{b}m "
                )

        output.append("\033[0m\n")

    sys.stdout.write("".join(output))
    sys.stdout.flush()

# Run
sys.stdout.write("\033[2J\033[?25l")
sys.stdout.flush()

try:
    while True:
        render()
        step()
        time.sleep(max(0, args.speed))

except KeyboardInterrupt:
    pass

finally:
    sys.stdout.write("\033[0m\033[?25h\n")
    sys.stdout.flush()
