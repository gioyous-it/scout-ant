import os
import time
import pygame
import numpy as np

# --- Configuration ---
DEFAULT_WINDOW_SIZE = 800
INITIAL_GRID_SIZE = 256
INITIAL_SPEED = 50
MIN_ADAPTIVE_SPEED = 25
MAX_STEPS_PER_FRAME = 150_000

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
    new_h, new_w = old_h * 2, old_w * 2
    new_grid = np.zeros((new_h, new_w), dtype=np.uint8)
    oy, ox = old_h // 2, old_w // 2
    new_grid[oy : oy + old_h, ox : ox + old_w] = grid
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
    c = INITIAL_GRID_SIZE // 2
    return grid, c, c, 0, c, c, c, c, 0, float(INITIAL_SPEED)


def advance_steps(grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y, count):
    for _ in range(count):
        if ant_x <= 2 or ant_x >= w - 3 or ant_y <= 2 or ant_y >= h - 3:
            grid = np.array(grid_list, dtype=np.uint8)
            grid, ant_x, ant_y, min_x, max_x, min_y, max_y = expand_grid(
                grid, ant_x, ant_y, min_x, max_x, min_y, max_y
            )
            h, w = grid.shape
            grid_list = grid.tolist()

        row = grid_list[ant_y]
        row[ant_x] = (row[ant_x] + 1) & 3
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


def get_buttons(win_size):
    btn_y = win_size + 15
    btn_h = 75
    gap = 8
    specs = [
        ("e", 1.3),
        ("pause", 1.15),
        ("step", 0.8),
        ("reset", 1.05),
        ("save", 1.0),
        ("down", 0.7),
        ("up", 0.7),
    ]
    total_weight = sum(w for _, w in specs)
    usable_w = win_size - gap * (len(specs) + 1)
    buttons = []
    x = float(gap)
    for bid, weight in specs:
        bw = usable_w * (weight / total_weight)
        buttons.append({"id": bid, "rect": pygame.Rect(int(x), btn_y, int(bw), btn_h)})
        x += bw + gap
    return buttons


def render_frame(
    screen,
    win_size,
    grid_list,
    w,
    h,
    ant_x,
    ant_y,
    min_x,
    max_x,
    min_y,
    max_y,
    buttons,
    adaptive_mode,
    paused,
    font,
    colors,
):
    puddle_w = max(1, max_x - min_x + 1)
    puddle_h = max(1, max_y - min_y + 1)
    view_size = max(16, int(max(puddle_w, puddle_h) * 1.25))

    x0 = (min_x + max_x) // 2 - view_size // 2
    y0 = (min_y + max_y) // 2 - view_size // 2

    stride = max(1, view_size // max(1, win_size))
    sampled_size = view_size // stride
    view_grid = np.zeros((sampled_size, sampled_size), dtype=np.uint8)

    src_x0 = max(0, x0)
    src_y0 = max(0, y0)
    src_x1 = min(w, x0 + sampled_size * stride)
    src_y1 = min(h, y0 + sampled_size * stride)

    if src_x1 > src_x0 and src_y1 > src_y0:
        sub_rows = [row[src_x0:src_x1:stride] for row in grid_list[src_y0:src_y1:stride]]
        sub = np.array(sub_rows, dtype=np.uint8)
        dst_x0 = (src_x0 - x0) // stride
        dst_y0 = (src_y0 - y0) // stride
        view_grid[dst_y0 : dst_y0 + sub.shape[0], dst_x0 : dst_x0 + sub.shape[1]] = sub

    rgb_array = PALETTE[view_grid]

    rel_ant_x = (ant_x - x0) // stride
    rel_ant_y = (ant_y - y0) // stride
    if 0 <= rel_ant_x < sampled_size and 0 <= rel_ant_y < sampled_size:
        rgb_array[rel_ant_y, rel_ant_x] = ANT_COLOR

    surf = pygame.surfarray.make_surface(np.transpose(rgb_array, (1, 0, 2)))
    screen.blit(pygame.transform.scale(surf, (win_size, win_size)), (0, 0))

    # Out-of-bounds mobile buttons (clipped on desktop; visible below square on Pydroid 3)
    screen.fill(colors["panel"], (0, win_size, win_size, 110))
    for btn in buttons:
        bid = btn["id"]
        rect = btn["rect"]
        if bid == "e":
            bg = colors["auto_on"] if adaptive_mode else colors["neutral"]
            label = "E:AUTO" if adaptive_mode else "E:MAN"
        elif bid == "pause":
            bg = colors["pause_on"] if paused else colors["neutral"]
            label = "PLAY" if paused else "PAUSE"
        elif bid == "step":
            bg = colors["step_on"] if paused else colors["disabled"]
            label = "+1"
        elif bid == "reset":
            bg = colors["reset"]
            label = "RST"
        elif bid == "save":
            bg = colors["save"]
            label = "SAVE"
        elif bid == "down":
            bg = colors["disabled"] if adaptive_mode else colors["active"]
            label = "-"
        elif bid == "up":
            bg = colors["disabled"] if adaptive_mode else colors["active"]
            label = "+"

        pygame.draw.rect(screen, bg, rect, border_radius=8)
        txt = font.render(label, True, colors["white"])
        screen.blit(txt, txt.get_rect(center=rect.center))

    pygame.display.flip()
    return puddle_w, puddle_h
def main():
    pygame.init()
    win_size = DEFAULT_WINDOW_SIZE
    screen = pygame.display.set_mode((win_size, win_size), pygame.RESIZABLE)
    pygame.display.set_caption("Infinite 4-Color Ant")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, max(18, win_size // 32))
    script_dir = os.path.dirname(os.path.abspath(__file__))
    buttons = get_buttons(win_size)

    colors = {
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

    (
        grid,
        ant_x,
        ant_y,
        ant_dir,
        min_x,
        max_x,
        min_y,
        max_y,
        total_steps,
        steps_per_frame,
    ) = create_initial_state()

    h, w = grid.shape
    grid_list = grid.tolist()

    paused = False
    adaptive_mode = True
    prev_span_sum = (max_x - min_x + 1) + (max_y - min_y + 1)

    last_stat_time = time.perf_counter()
    last_stat_steps = 0
    actual_sps = 0

    def trigger_reset():
        nonlocal grid, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y
        nonlocal total_steps, steps_per_frame, h, w, grid_list
        nonlocal prev_span_sum, last_stat_steps, last_stat_time
        (
            grid,
            ant_x,
            ant_y,
            ant_dir,
            min_x,
            max_x,
            min_y,
            max_y,
            total_steps,
            steps_per_frame,
        ) = create_initial_state()
        h, w = grid.shape
        grid_list = grid.tolist()
        prev_span_sum = 2
        last_stat_steps = 0
        last_stat_time = time.perf_counter()

    def trigger_save():
        filename = f"ant_step_{total_steps}_{int(time.time())}.png"
        filepath = os.path.join(script_dir, filename)
        sim_view = screen.subsurface((0, 0, win_size, win_size))
        pygame.image.save(sim_view, filepath)
        print(f"Saved screenshot -> {filepath}")

    def step_once():
        nonlocal grid_list, w, h, ant_x, ant_y, ant_dir
        nonlocal min_x, max_x, min_y, max_y, total_steps, prev_span_sum
        grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y = advance_steps(
            grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y, 1
        )
        total_steps += 1
        prev_span_sum = (max_x - min_x + 1) + (max_y - min_y + 1)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                win_size = max(200, min(event.w, event.h))
                screen = pygame.display.set_mode((win_size, win_size), pygame.RESIZABLE)
                font = pygame.font.SysFont(None, max(18, win_size // 32))
                buttons = get_buttons(win_size)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key in (pygame.K_RIGHT, pygame.K_PERIOD) and paused:
                    step_once()
                elif event.key == pygame.K_e:
                    adaptive_mode = not adaptive_mode
                elif event.key == pygame.K_r:
                    trigger_reset()
                elif event.key == pygame.K_s:
                    trigger_save()
                elif event.key == pygame.K_UP and not adaptive_mode:
                    steps_per_frame = min(steps_per_frame * 2.0, float(MAX_STEPS_PER_FRAME))
                elif event.key == pygame.K_DOWN and not adaptive_mode:
                    steps_per_frame = max(1.0, steps_per_frame / 2.0)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                for btn in buttons:
                    if btn["rect"].collidepoint(pos):
                        bid = btn["id"]
                        if bid == "e":
                            adaptive_mode = not adaptive_mode
                        elif bid == "pause":
                            paused = not paused
                        elif bid == "step" and paused:
                            step_once()
                        elif bid == "reset":
                            trigger_reset()
                        elif bid == "save":
                            trigger_save()
                        elif bid == "up" and not adaptive_mode:
                            steps_per_frame = min(steps_per_frame * 2.0, float(MAX_STEPS_PER_FRAME))
                        elif bid == "down" and not adaptive_mode:
                            steps_per_frame = max(1.0, steps_per_frame / 2.0)

        if not paused:
            steps_to_run = int(steps_per_frame)
            grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y = advance_steps(
                grid_list, w, h, ant_x, ant_y, ant_dir, min_x, max_x, min_y, max_y, steps_to_run
            )
            total_steps += steps_to_run

            curr_span_sum = (max_x - min_x + 1) + (max_y - min_y + 1)
            boundary_growth = curr_span_sum - prev_span_sum
            prev_span_sum = curr_span_sum

            if adaptive_mode:
                if boundary_growth == 0:
                    steps_per_frame = min(
                        steps_per_frame * 1.18 + 25.0, float(MAX_STEPS_PER_FRAME)
                    )
                else:
                    dampen = 1.0 + (boundary_growth * 0.65)
                    steps_per_frame = max(float(MIN_ADAPTIVE_SPEED), steps_per_frame / dampen)

        puddle_w, puddle_h = render_frame(
            screen,
            win_size,
            grid_list,
            w,
            h,
            ant_x,
            ant_y,
            min_x,
            max_x,
            min_y,
            max_y,
            buttons,
            adaptive_mode,
            paused,
            font,
            colors,
        )

        now = time.perf_counter()
        if now - last_stat_time >= 0.5:
            actual_sps = int((total_steps - last_stat_steps) / (now - last_stat_time))
            last_stat_steps = total_steps
            last_stat_time = now

        mode_label = "ADAPTIVE" if adaptive_mode else "MANUAL"
        pygame.display.set_caption(
            f"Steps: {total_steps:,} | {actual_sps / 1e6:.2f}M steps/s | "
            f"Puddle: {puddle_w}x{puddle_h} | E: {mode_label}"
        )
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
