# Scout Ant

![Scout Ant Icon](icon.svg) Scout Ant

**Scout Ant** is a 4-color, look-ahead cellular automaton (`Post-Move LRFU`) that generates an endlessly expanding, non-periodic fractal structure from a single starting cell.

**[▶ Launch Live Simulation](https://gioyous-it.github.io/scout-ant/)**

![Scout Ant 512x512 Fractal Preview](preview.png)


Unlike standard Langton's Ant or classic Turmites—which read a cell's color *before* moving—Scout Ant **shifts the current cell's color first, steps forward, and turns based on the destination cell's color**.

---

## How It Works (Algorithm & Recreation)

### 1. Grid & Initial State
* **Grid:** An unbounded 2D grid of square cells, initially filled entirely with **Red (`0`)**.
* **Color Cycle:** Each cell cycles through four states in order:
  `0: Red` → `1: Yellow` → `2: Green` → `3: Blue` → `0: Red`
* **Ant:** A single agent placed at the center of the grid facing **Up** (`0°`).

### 2. Step Execution Loop
On every discrete step, execute these three operations in exact order:

1. **Shift:** Increment the color of the cell the ant is currently standing on by `+1` (wrapping `Blue` back to `Red`).
2. **Step:** Move forward `1` cell in the ant's current facing direction.
3. **Scout & Turn:** Read the color of the **new** cell the ant just landed on and update its facing direction:
   * **Red (`0`):** Turn **Left** (`-90°`)
   * **Yellow (`1`):** Turn **Right** (`+90°`)
   * **Green (`2`):** Continue **Forward** (`0°` — no turn)
   * **Blue (`3`):** Turn **Back** (`180°` U-turn)

### 3. Infinite Auto-Scaling Viewport (Optional Renderer Spec)
To observe growth indefinitely without hitting a fixed canvas border:
* Track the bounding box (`min_x`, `max_x`, `min_y`, `max_y`) of all visited cells.
* Expand the underlying grid array dynamically whenever the ant approaches an edge.
* Set the camera viewport to **`1.25x`** the largest dimension of the active bounding box, subsampling pixels via stride once the bounding box exceeds the window resolution.

---

## Running & Building

### Web / GitHub Pages (`index.html`)
1. Rename `scout_ant.html` to `index.html` in the root of your repository.
2. Open `index.html` directly in any desktop or mobile browser, or enable **GitHub Pages** (`Settings → Pages → Deploy from branch`).

### Python (`scout_ant.py`)
Requires Python 3 and `pygame` + `numpy`:

```bash
pip install pygame numpy
python scout_ant.py
```

#### Packaging a Standalone Executable (PyInstaller)
To compile `scout_ant.py` into a standalone desktop binary with a 4-color icon:

```bash
pip install pyinstaller pillow
python -c "from PIL import Image, ImageDraw; img = Image.new('RGB', (64, 64), (255, 0, 0)); d = ImageDraw.Draw(img); d.rectangle([32, 0, 64, 32], (255, 255, 0)); d.rectangle([0, 32, 32, 64], (0, 200, 0)); d.rectangle([32, 32, 64, 64], (0, 100, 255)); d.rectangle([24, 24, 40, 40], (0, 0, 0)); img.save('scout_ant.ico')"
pyinstaller --onefile --windowed --icon=scout_ant.ico --name="Scout Ant" scout_ant.py
```

### Controls
* **`E` / `E:AUTO`:** Toggle adaptive speed (accelerates when churning internally; slows down when expanding the outer perimeter).
* **`Space` / `PAUSE`:** Pause or resume.
* **`Right Arrow` / `.` / `+1`:** Advance 1 single step while paused.
* **`Up` / `Down` / `+` / `-`:** Adjust speed manually when `E` is off.
* **`R` / `RST`:** Reset simulation.
* **`S` / `SAVE`:** Save a PNG snapshot of the simulation canvas.

---

## License — CC0 1.0 Universal (Public Domain)

This work is dedicated to the public domain under **CC0 1.0 Universal**.

You are completely free to copy, modify, recreate, distribute, and sell this algorithm, source code, and any generated outputs for any purpose—commercial or non-commercial—without asking permission or providing attribution.
