# Scout Ant

![Scout Ant Icon](icon.svg) Scout Ant

[![Build](https://github.com/gioyous-it/scout-ant/actions/workflows/ci.yml/badge.svg)](https://github.com/gioyous-it/scout-ant/actions/workflows/ci.yml)
![Stars](https://img.shields.io/github/stars/gioyous-it/scout-ant?style=flat)
![License](https://img.shields.io/github/license/gioyous-it/scout-ant?style=flat)
![Last Commit](https://img.shields.io/github/last-commit/gioyous-it/scout-ant?style=flat)
![Repo Size](https://img.shields.io/github/repo-size/gioyous-it/scout-ant?style=flat)

(Scout Ant's Alghorithm Is completely defined at SHEET.md, Which Is In the Public Domain, and can be used to Recreate It by Yourself.)


**Scout Ant** is a 4-color, look-ahead cellular automaton (`Post-Move LRFU`) that generates an endlessly expanding, non-periodic fractal structure from a single starting cell.

**[▶ Launch Live Simulation](https://gioyous-it.github.io/scout-ant/)**

![Scout Ant 512x512 Fractal Preview](preview.png)

Unlike standard Langton's Ant or classic Turmites—which read a cell's color *before* moving—Scout Ant **shifts the current cell's color first, steps forward, and turns based on the destination cell's color**.

---

## How It Works

### 1. Grid & Initial State

- **Grid:** An unbounded 2D grid of square cells, initially filled entirely with **Red (`0`)**.
- **Color Cycle:** Each cell cycles through four states:
  `0: Red` → `1: Yellow` → `2: Green` → `3: Blue` → `0: Red`
- **Ant:** A single agent placed at the center of the grid facing **Up** (`0°`).

### 2. Step Execution Loop

On every discrete step, execute these three operations in exact order:

1. **Shift:** Increment the color of the cell the ant is currently standing on by `+1`, wrapping Blue back to Red.
2. **Step:** Move forward one cell in the ant's current facing direction.
3. **Scout & Turn:** Read the color of the new cell the ant just landed on and update its facing direction:

   - **Red (`0`):** Turn Left (`-90°`).
   - **Yellow (`1`):** Turn Right (`+90°`).
   - **Green (`2`):** Continue Forward (`0°`).
   - **Blue (`3`):** Turn Back (`180°`).

### 3. Rendering

Implementations dynamically expand their grids as needed and adjust the viewport to keep the growing structure visible.

---

## Implementations

Scout Ant has four implementations:

| Implementation | File | Technology |
|---|---|---|
| Web | `ant.html` | HTML, CSS, JavaScript |
| Python | `ant.py` | Python, Pygame, NumPy |
| C++ | `scout_ant.cpp` | C++, SDL2 |
| Rust | `scout_ant.rs` | Rust, SDL2 |

The implementations share the same underlying automaton rules, while using their respective rendering and runtime systems.

---

## Running

### Web

Open `ant.html` in a modern browser, or visit the live simulation:

**[Launch Scout Ant](https://gioyous-it.github.io/scout-ant/)**

The repository's `index.html` redirects to `ant.html`, making it suitable for GitHub Pages.

### Python

Requires Python 3, Pygame, and NumPy.

```bash
pip install pygame numpy
python ant.py
```

### C++

Requires a C++17 compiler and SDL2 development libraries.

On Ubuntu or Debian:

```bash
sudo apt install build-essential libsdl2-dev pkg-config
```

Compile and run:

```bash
g++ -std=c++17 -O3 -Wall -Wextra scout_ant.cpp -o scout-ant $(sdl2-config --cflags --libs)
./scout-ant
```

### Rust

Requires Rust and Cargo, plus SDL2 development libraries.

On Ubuntu or Debian:

```bash
sudo apt install libsdl2-dev pkg-config
```

Build and run:

```bash
cargo run --release
```

The Rust implementation uses the repository's `Cargo.toml` manifest.

---

## Controls

Controls may differ slightly between implementations.

The interactive implementations provide controls for simulation speed, pausing, stepping, resetting, saving snapshots, and fullscreen mode where supported.

---

## Project Structure

```text
scout-ant/
├── README.md
├── LICENSE
├── Cargo.toml
├── ant.html
├── ant.py
├── scout_ant.cpp
├── scout_ant.rs
├── index.html
├── icon.svg
└── preview.png
```

---

## License — CC0 1.0 Universal

This project is dedicated to the public domain under **CC0 1.0 Universal**.

You are free to copy, modify, recreate, distribute, and sell this algorithm, source code, and generated outputs for any purpose, commercial or non-commercial, without asking permission or providing attribution.
