import os
import time

import numpy as np
import pygame

# --- Configuration ---
DEFAULT_WINDOW_SIZE = (800, 900)
INITIAL_GRID_SIZE = 256
INITIAL_SPEED = 50.0
MIN_ADAPTIVE_SPEED = 25.0
MAX_STEPS_PER_FRAME = 150_000.0
TARGET_VISIBLE_CHANGE = 0.006  # Aim for about 0.6% of sampled screen cells changing per frame.
ADAPTIVE_MIN_FACTOR = 0.72
ADAPTIVE_MAX_FACTOR = 1.30

PALETTE = np.array(
    [
        (255, 0, 0),    # 0: Red
        (255, 255, 0),  # 1: Yellow
        (0, 200, 0),    # 2: Green
        (0, 100, 255),  # 3: Blue
    ],
    dtype=np.uint8,
)
ANT_COLOR = (0, 0, 0)
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)


def expand_grid(grid, ant_x, ant_y, min_x, max_x, min_y, max_y):
    old_h, old_w = grid.shape
    new_grid = np.zeros((old_h * 2, old_w * 2), dtype=np.uint8)
    oy, ox = old_h // 2, old_w // 2
    new_grid[oy:oy + old_h, ox:ox + old_w] = grid
    return (
        new_grid,
        ant_x + ox,
        ant_y + oy,
        min_x + ox,
        max_x + ox,
        min_y + oy,
        max_y + oy,
    )


def create_initial_state():
    grid = np.zeros((INITIAL_GRID_SIZE, INITIAL_GRID_SIZE), dtype=np.uint8)
    center = INITIAL_GRID_SIZE // 2
    return grid, center, center, 0, center, center, center, center, 0, INITIAL_SPEED


def advance_steps(grid_list, w, h, ant_x, ant_y, ant_dir,
                  min_x, max_x, min_y, max_y, count):
    for _ in range(count):
        if ant_x <= 2 or ant_x >= w - 3 or ant_y <= 2 or ant_y >= h - 3:
            grid = np.asarray(grid_list, dtype=np.uint8)
            grid, ant_x, ant_y, min_x, max_x, min_y, max_y = expand_grid(
                grid, ant_x, ant_y, min_x, max_x, min_y, max_y
            )
            h, w = grid.shape
            grid_list = grid.tolist()

        grid_list[ant_y][ant_x] = (grid_list[ant_y][ant_x] + 1) & 3
        ant_x += DX[ant_dir]
        ant_y += DY[ant_dir]

        if ant_x < min_x:
            min_x = ant_x
        elif ant_x > max_x:
            max_x = ant_x
        if ant_y < min_y:
            min_y = ant_y
        elif ant_y > max_y:
            max_y = ant_y

        cell_color = grid_list[ant_y][ant_x]
        if cell_color == 0:
            ant_dir = (ant_dir - 1) & 3
        elif cell_color == 1:
            ant_dir = (ant_dir + 1) & 3
        elif cell_color == 3:
            ant_dir = (ant_dir + 2) & 3

    return grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y


def view_geometry(min_x, max_x, min_y, max_y):
    puddle_w = max(1, max_x - min_x + 1)
    puddle_h = max(1, max_y - min_y + 1)
    view_size = max(16, int(max(puddle_w, puddle_h) * 1.25))
    x0 = (min_x + max_x) // 2 - view_size // 2
    y0 = (min_y + max_y) // 2 - view_size // 2
    return puddle_w, puddle_h, view_size, x0, y0


def sample_view(grid_list, w, h, ant_x, ant_y,
                min_x, max_x, min_y, max_y, sample_w, sample_h):
    """Sample the currently visible square world into screen-shaped cell data."""
    _, _, view_size, x0, y0 = view_geometry(min_x, max_x, min_y, max_y)
    xs = x0 + (np.arange(sample_w, dtype=np.int64) * view_size // sample_w)
    ys = y0 + (np.arange(sample_h, dtype=np.int64) * view_size // sample_h)
    valid_x = (xs >= 0) & (xs < w)
    valid_y = (ys >= 0) & (ys < h)
    result = np.zeros((sample_h, sample_w), dtype=np.uint8)

    # Convert only the sampled cells, not the entire (potentially enormous) grid.
    valid_x_indices = np.flatnonzero(valid_x)
    for sy in np.flatnonzero(valid_y):
        row = grid_list[int(ys[sy])]
        result[sy, valid_x_indices] = np.fromiter(
            (row[int(xs[sx])] for sx in valid_x_indices),
            dtype=np.uint8,
            count=len(valid_x_indices),
        )

    ant_sx = int((ant_x - x0) * sample_w // view_size)
    ant_sy = int((ant_y - y0) * sample_h // view_size)
    if 0 <= ant_sx < sample_w and 0 <= ant_sy < sample_h:
        result[ant_sy, ant_sx] = 4  # Distinguish the ant from every terrain color.
    return result


def update_adaptive_speed(steps_per_frame, changed_fraction, ema):
    """Bounded feedback controller: maximize speed while limiting visible change."""
    ema = changed_fraction if ema is None else (ema * 0.72 + changed_fraction * 0.28)
    if ema < TARGET_VISIBLE_CHANGE * 0.70:
        ratio = TARGET_VISIBLE_CHANGE / max(ema, TARGET_VISIBLE_CHANGE * 0.08)
        factor = min(ADAPTIVE_MAX_FACTOR, max(1.0, ratio ** 0.5))
    elif ema > TARGET_VISIBLE_CHANGE * 1.40:
        ratio = TARGET_VISIBLE_CHANGE / ema
        factor = max(ADAPTIVE_MIN_FACTOR, min(1.0, ratio ** 0.5))
    else:
        factor = 1.0
    return min(MAX_STEPS_PER_FRAME, max(MIN_ADAPTIVE_SPEED, steps_per_frame * factor)), ema


def get_buttons(screen_w, screen_h):
    specs = [
        ("e", 1.15), ("pause", 1.05), ("step", 0.65), ("reset", 0.8),
        ("save", 0.8), ("down", 0.55), ("up", 0.55), ("fullscreen", 1.0),
    ]
    gap = max(4, min(9, screen_w // 110))
    button_h = max(42, min(64, screen_h // 13))
    y = screen_h - button_h - gap
    usable_w = max(1, screen_w - gap * (len(specs) + 1))
    total_weight = sum(weight for _, weight in specs)
    buttons = []
    x = float(gap)
    for bid, weight in specs:
        width = usable_w * weight / total_weight
        buttons.append({
            "id": bid,
            "rect": pygame.Rect(round(x), y, max(1, round(width)), button_h),
        })
        x += width + gap
    return buttons


def render_frame(screen, grid_list, w, h, ant_x, ant_y,
                 min_x, max_x, min_y, max_y, buttons,
                 adaptive_mode, paused, fullscreen, font, colors):
    screen_w, screen_h = screen.get_size()
    panel_h = max(66, min(94, screen_h // 8))
    if fullscreen:
        sim_rect = pygame.Rect(0, 0, screen_w, screen_h)
        panel_y = screen_h - panel_h
    else:
        sim_size = max(1, min(screen_w, screen_h - panel_h - 12))
        sim_rect = pygame.Rect((screen_w - sim_size) // 2, 0, sim_size, sim_size)
        panel_y = screen_h - panel_h

    _, _, view_size, x0, y0 = view_geometry(min_x, max_x, min_y, max_y)
    out_w, out_h = max(1, sim_rect.width), max(1, sim_rect.height)
    view_grid = sample_view(
        grid_list, w, h, ant_x, ant_y, min_x, max_x, min_y, max_y, out_w, out_h
    )
    rgb = PALETTE[view_grid.clip(0, 3)]
    ant_mask = view_grid == 4
    rgb[ant_mask] = ANT_COLOR
    surface = pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))
    screen.fill(colors["background"])
    screen.blit(surface, sim_rect)

    panel = pygame.Rect(0, panel_y, screen_w, screen_h - panel_y)
    pygame.draw.rect(screen, colors["panel"], panel)
    for button in buttons:
        bid, rect = button["id"], button["rect"]
        if bid == "e":
            bg, label = (colors["auto_on"], "E:AUTO") if adaptive_mode else (colors["neutral"], "E:MAN")
        elif bid == "pause":
            bg, label = (colors["pause_on"], "PLAY") if paused else (colors["neutral"], "PAUSE")
        elif bid == "step":
            bg, label = (colors["step_on"], "+1") if paused else (colors["disabled"], "+1")
        elif bid == "reset":
            bg, label = colors["reset"], "RST"
        elif bid == "save":
            bg, label = colors["save"], "SAVE"
        elif bid == "down":
            bg, label = (colors["disabled"], "-") if adaptive_mode else (colors["active"], "-")
        elif bid == "up":
            bg, label = (colors["disabled"], "+") if adaptive_mode else (colors["active"], "+")
        else:
            bg, label = colors["neutral"], "EXIT FULL" if fullscreen else "FULL"
        pygame.draw.rect(screen, bg, rect, border_radius=8)
        text_surface = font.render(label, True, colors["white"])
        screen.blit(text_surface, text_surface.get_rect(center=rect.center))

    pygame.display.flip()
    puddle_w, puddle_h, _, _, _ = view_geometry(min_x, max_x, min_y, max_y)
    return puddle_w, puddle_h


def main():
    pygame.init()
    screen = pygame.display.set_mode(DEFAULT_WINDOW_SIZE, pygame.RESIZABLE)
    pygame.display.set_caption("Scout Ant")
    clock = pygame.time.Clock()
    script_dir = os.path.dirname(os.path.abspath(__file__))

    colors = {
        "background": pygame.Color("#101014"),
        "panel": pygame.Color("#16161A"),
        "auto_on": pygame.Color("#2D8C4B"),
        "pause_on": pygame.Color("#B46E23"),
        "step_on": pygame.Color("#7E46B8"),
        "reset": pygame.Color("#962D2D"),
        "save": pygame.Color("#2D64A5"),
        "neutral": pygame.Color("#41414B"),
        "active": pygame.Color("#4B4B58"),
        "disabled": pygame.Color("#2D2D34"),
        "white": pygame.Color("#FFFFFF"),
    }

    def make_font():
        width, height = screen.get_size()
        return pygame.font.SysFont(None, max(16, min(27, min(width, height) // 30)))

    font = make_font()
    fullscreen = False
    buttons = get_buttons(*screen.get_size())

    (
        grid, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y,
        total_steps, steps_per_frame,
    ) = create_initial_state()
    h, w = grid.shape
    grid_list = grid.tolist()

    paused = False
    adaptive_mode = True
    visible_change_ema = None
    last_stat_time = time.perf_counter()
    last_stat_steps = 0
    actual_sps = 0

    def rebuild_buttons():
        nonlocal buttons, font
        buttons = get_buttons(*screen.get_size())
        font = make_font()

    def trigger_reset():
        nonlocal grid, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y
        nonlocal total_steps, steps_per_frame, h, w, grid_list, visible_change_ema
        nonlocal last_stat_steps, last_stat_time
        (
            grid, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y,
            total_steps, steps_per_frame,
        ) = create_initial_state()
        h, w = grid.shape
        grid_list = grid.tolist()
        visible_change_ema = None
        last_stat_steps = 0
        last_stat_time = time.perf_counter()

    def trigger_save():
        filename = f"scout_ant_step_{total_steps}_{int(time.time())}.png"
        filepath = os.path.join(script_dir, filename)
        pygame.image.save(screen, filepath)
        print(f"Saved screenshot -> {filepath}")

    def step_once():
        nonlocal grid_list, w, h, ant_x, ant_y, ant_dir
        nonlocal min_x, max_x, min_y, max_y, total_steps, visible_change_ema
        grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y = advance_steps(
            grid_list, w, h, ant_x, ant_y, ant_dir,
            min_x, max_x, min_y, max_y, 1,
        )
        total_steps += 1
        visible_change_ema = None

    def toggle_fullscreen():
        nonlocal screen, fullscreen
        if fullscreen:
            screen = pygame.display.set_mode(DEFAULT_WINDOW_SIZE, pygame.RESIZABLE)
            fullscreen = False
        else:
            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            fullscreen = True
        rebuild_buttons()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE and not fullscreen:
                screen = pygame.display.set_mode(
                    (max(480, event.w), max(420, event.h)), pygame.RESIZABLE
                )
                rebuild_buttons()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE and fullscreen:
                    toggle_fullscreen()
                elif event.key == pygame.K_F11:
                    toggle_fullscreen()
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key in (pygame.K_RIGHT, pygame.K_PERIOD) and paused:
                    step_once()
                elif event.key == pygame.K_e:
                    adaptive_mode = not adaptive_mode
                    visible_change_ema = None
                elif event.key == pygame.K_r:
                    trigger_reset()
                elif event.key == pygame.K_s:
                    trigger_save()
                elif event.key == pygame.K_UP and not adaptive_mode:
                    steps_per_frame = min(steps_per_frame * 2.0, MAX_STEPS_PER_FRAME)
                elif event.key == pygame.K_DOWN and not adaptive_mode:
                    steps_per_frame = max(1.0, steps_per_frame / 2.0)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for button in buttons:
                    if button["rect"].collidepoint(event.pos):
                        bid = button["id"]
                        if bid == "e":
                            adaptive_mode = not adaptive_mode
                            visible_change_ema = None
                        elif bid == "pause":
                            paused = not paused
                        elif bid == "step" and paused:
                            step_once()
                        elif bid == "reset":
                            trigger_reset()
                        elif bid == "save":
                            trigger_save()
                        elif bid == "up" and not adaptive_mode:
                            steps_per_frame = min(steps_per_frame * 2.0, MAX_STEPS_PER_FRAME)
                        elif bid == "down" and not adaptive_mode:
                            steps_per_frame = max(1.0, steps_per_frame / 2.0)
                        elif bid == "fullscreen":
                            toggle_fullscreen()
                        break

        if not paused:
            screen_w, screen_h = screen.get_size()
            sample_w = max(64, min(256, screen_w // 6))
            sample_h = max(64, min(256, screen_h // 6))
            before = None
            if adaptive_mode:
                before = sample_view(
                    grid_list, w, h, ant_x, ant_y, min_x, max_x, min_y, max_y,
                    sample_w, sample_h,
                )

            steps_to_run = max(1, int(steps_per_frame))
            grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y = advance_steps(
                grid_list, w, h, ant_x, ant_y, ant_dir,
                min_x, max_x, min_y, max_y, steps_to_run,
            )
            total_steps += steps_to_run

            if adaptive_mode:
                after = sample_view(
                    grid_list, w, h, ant_x, ant_y, min_x, max_x, min_y, max_y,
                    sample_w, sample_h,
                )
                changed_fraction = float(np.count_nonzero(before != after)) / before.size
                steps_per_frame, visible_change_ema = update_adaptive_speed(
                    steps_per_frame, changed_fraction, visible_change_ema
                )

        puddle_w, puddle_h = render_frame(
            screen, grid_list, w, h, ant_x, ant_y,
            min_x, max_x, min_y, max_y, buttons,
            adaptive_mode, paused, fullscreen, font, colors,
        )

        now = time.perf_counter()
        if now - last_stat_time >= 0.5:
            actual_sps = int((total_steps - last_stat_steps) / (now - last_stat_time))
            last_stat_steps = total_steps
            last_stat_time = now

        mode = "ADAPTIVE" if adaptive_mode else "MANUAL"
        pygame.display.set_caption(
            f"Scout Ant | Steps: {total_steps:,} | {actual_sps / 1e6:.2f}M steps/s | "
            f"Puddle: {puddle_w}x{puddle_h} | E: {mode} | "
            f"Target visible change: {TARGET_VISIBLE_CHANGE:.1%}"
        )
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
