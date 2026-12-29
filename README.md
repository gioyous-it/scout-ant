# Scout Ant

![Scout Ant Icon](icon.svg) Scout Ant

**Scout Ant** is a four-color, look-ahead cellular automaton (`Post-Move LRFU`) that generates an endlessly expanding, non-periodic fractal structure from a single starting cell.

**[▶ Launch Live Simulation](https://gioyous-it.github.io/scout-ant/)**

![Scout Ant 512x512 Fractal Preview](preview.png)

Scout Ant is available in four implementations:

- **Web:** HTML and JavaScript.
- **Python:** Python, Pygame and NumPy.
- **C++:** Native SDL2 application.
- **Rust:** Native SDL2 application.

All implementations follow the same underlying Scout Ant algorithm.

Unlike standard Langton's Ant or classic Turmites—which read a cell's color *before* moving—Scout Ant **changes the current cell's color first, moves forward, and decides how to turn based on the destination cell's color**.

---

## How It Works

### 1. Grid and Initial State

- **Grid:** An unbounded 2D grid of square cells, initially filled entirely with Red (`0`).
- **Color cycle:** Each cell cycles through four states:

  `0: Red` → `1: Yellow` → `2: Green` → `3: Blue` → `0: Red`

- **Ant:** A single agent starts at the center of the grid, facing Up.

### 2. Step Execution

Every simulation step executes these operations in this exact order:

1. **Shift:** Increment the color of the cell the ant is currently standing on by `1`, wrapping Blue back to Red.
2. **Move:** Move forward by one cell in the current direction.
3. **Scout and turn:** Read the color of the destination cell and update the ant's direction:

| Destination color | Action |
|---|---|
| Red (`0`) | Turn left (`-90°`) |
| Yellow (`1`) | Turn right (`+90°`) |
| Green (`2`) | Continue forward (`0°`) |
| Blue (`3`) | Turn around (`180°`) |

### 3. Expanding Grid

The grid expands dynamically when the ant approaches its boundaries.

The expansion preserves the existing cells and the ant's position, allowing the simulation to continue without a fixed world boundary.

### 4. Viewport

The visible area follows the explored region.

The viewport scales with the largest dimension of the visited bounding box, using a factor of approximately `1.25`. Rendering implementations can sample the grid to display large regions efficiently.

---

## Implementations

### Web — HTML and JavaScript

Files:
- `ant.html` — complete browser implementation.
- `index.html` — redirects to `ant.html`.

No installation or compilation is required.

Open `index.html` in a modern browser, or use the hosted simulation:

**[Launch Scout Ant](https://gioyous-it.github.io/scout-ant/)**

### Python — Pygame and NumPy

File:
- `ant.py`

Requirements:
- Python 3
- Pygame
- NumPy

Install dependencies:

```bash
python -m pip install pygame numpy
