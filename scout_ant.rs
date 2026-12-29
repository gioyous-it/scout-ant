
use sdl2::event::Event;
use sdl2::keyboard::Keycode;
use sdl2::pixels::Color;
use sdl2::rect::Rect;
use std::time::Instant;

const INITIAL_SIZE: usize = 256;
const INITIAL_SPEED: f64 = 50.0;
const MIN_ADAPTIVE_SPEED: f64 = 25.0;
const MAX_SPEED: f64 = 150_000.0;
const TARGET_CHANGE: f64 = 0.006;

const DX: [i32; 4] = [0, 1, 0, -1];
const DY: [i32; 4] = [-1, 0, 1, 0];

const PALETTE: [Color; 4] = [
    Color::RGB(255, 0, 0),
    Color::RGB(255, 255, 0),
    Color::RGB(0, 200, 0),
    Color::RGB(0, 100, 255),
];

struct ScoutAnt {
    w: usize,
    h: usize,
    grid: Vec<u8>,

    x: usize,
    y: usize,
    dir: usize,

    min_x: usize,
    max_x: usize,
    min_y: usize,
    max_y: usize,

    steps: u64,
    speed: f64,
    visible_ema: Option<f64>,

    paused: bool,
    adaptive: bool,
}

impl ScoutAnt {
    fn new() -> Self {
        let middle = INITIAL_SIZE / 2;

        Self {
            w: INITIAL_SIZE,
            h: INITIAL_SIZE,
            grid: vec![0; INITIAL_SIZE * INITIAL_SIZE],

            x: middle,
            y: middle,
            dir: 0,

            min_x: middle,
            max_x: middle,
            min_y: middle,
            max_y: middle,

            steps: 0,
            speed: INITIAL_SPEED,
            visible_ema: None,

            paused: false,
            adaptive: true,
        }
    }

    fn reset(&mut self) {
        *self = Self::new();
    }

    fn expand(&mut self) {
        let old_w = self.w;
        let old_h = self.h;

        let new_w = old_w * 2;
        let new_h = old_h * 2;

        let ox = old_w / 2;
        let oy = old_h / 2;

        let mut next = vec![0u8; new_w * new_h];

        for row in 0..old_h {
            let old_start = row * old_w;
            let new_start = (row + oy) * new_w + ox;

            next[new_start..new_start + old_w]
                .copy_from_slice(
                    &self.grid[old_start..old_start + old_w]
                );
        }

        self.grid = next;
        self.w = new_w;
        self.h = new_h;

        self.x += ox;
        self.y += oy;

        self.min_x += ox;
        self.max_x += ox;
        self.min_y += oy;
        self.max_y += oy;
    }

    fn step(&mut self) {
        if self.x <= 2
            || self.x >= self.w - 3
            || self.y <= 2
            || self.y >= self.h - 3
        {
            self.expand();
        }

        // 1. Change the cell underneath the ant.
        let current = self.y * self.w + self.x;
        self.grid[current] = (self.grid[current] + 1) & 3;

        // 2. Move forward.
        self.x = (self.x as i32 + DX[self.dir]) as usize;
        self.y = (self.y as i32 + DY[self.dir]) as usize;

        self.min_x = self.min_x.min(self.x);
        self.max_x = self.max_x.max(self.x);
        self.min_y = self.min_y.min(self.y);
        self.max_y = self.max_y.max(self.y);

        // 3. Inspect the destination cell and turn.
        let color = self.grid[self.y * self.w + self.x];

        match color {
            0 => self.dir = (self.dir + 3) & 3,
            1 => self.dir = (self.dir + 1) & 3,
            2 => {}
            3 => self.dir = (self.dir + 2) & 3,
            _ => unreachable!(),
        }
    }

    fn advance(&mut self, count: usize) {
        for _ in 0..count {
            self.step();
        }

        self.steps += count as u64;
    }

    fn puddle_w(&self) -> usize {
        self.max_x - self.min_x + 1
    }

    fn puddle_h(&self) -> usize {
        self.max_y - self.min_y + 1
    }

    fn view_size(&self) -> usize {
        ((self.puddle_w().max(self.puddle_h()) as f64 * 1.25)
            .floor() as usize)
            .max(16)
    }

    fn view_x(&self) -> i32 {
        ((self.min_x + self.max_x) / 2) as i32
            - (self.view_size() / 2) as i32
    }

    fn view_y(&self) -> i32 {
        ((self.min_y + self.max_y) / 2) as i32
            - (self.view_size() / 2) as i32
    }

    fn sample(&self, sw: usize, sh: usize) -> Vec<u8> {
        let mut result = vec![0u8; sw * sh];

        let vs = self.view_size();
        let x0 = self.view_x();
        let y0 = self.view_y();

        for sy in 0..sh {
            let gy = y0 + (sy * vs / sh) as i32;

            if gy < 0 || gy >= self.h as i32 {
                continue;
            }

            for sx in 0..sw {
                let gx = x0 + (sx * vs / sw) as i32;

                if gx >= 0 && gx < self.w as i32 {
                    result[sy * sw + sx] =
                        self.grid[gy as usize * self.w + gx as usize];
                }
            }
        }

        let ax = (self.x as i32 - x0) * sw as i32 / vs as i32;
        let ay = (self.y as i32 - y0) * sh as i32 / vs as i32;

        if ax >= 0 && ax < sw as i32
            && ay >= 0 && ay < sh as i32
        {
            result[ay as usize * sw + ax as usize] = 4;
        }

        result
    }

    fn adapt(&mut self, changed_fraction: f64) {
        let ema = match self.visible_ema {
            None => changed_fraction,
            Some(previous) =>
                previous * 0.72 + changed_fraction * 0.28,
        };

        self.visible_ema = Some(ema);

        let factor = if ema < TARGET_CHANGE * 0.70 {
            let ratio = TARGET_CHANGE
                / ema.max(TARGET_CHANGE * 0.08);

            ratio.sqrt().clamp(1.0, 1.30)
        } else if ema > TARGET_CHANGE * 1.40 {
            (TARGET_CHANGE / ema).sqrt().clamp(0.72, 1.0)
        } else {
            1.0
        };

        self.speed = (self.speed * factor)
            .clamp(MIN_ADAPTIVE_SPEED, MAX_SPEED);
    }
}

fn save_bmp(
    canvas: &mut sdl2::render::Canvas<sdl2::video::Window>
) {
    use sdl2::pixels::PixelFormatEnum;

    let (width, height) = canvas.output_size().unwrap_or((800, 800));

    let pixels = match canvas.read_pixels(
        None,
        PixelFormatEnum::ARGB8888
    ) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("Screenshot failed: {e}");
            return;
        }
    };

    let image_size = pixels.len() as u32;
    let file_size = 54 + image_size;

    let mut bmp = Vec::with_capacity(file_size as usize);

    // BMP file header.
    bmp.extend_from_slice(b"BM");
    bmp.extend_from_slice(&file_size.to_le_bytes());
    bmp.extend_from_slice(&[0; 4]);
    bmp.extend_from_slice(&54u32.to_le_bytes());

    // DIB header.
    bmp.extend_from_slice(&40u32.to_le_bytes());
    bmp.extend_from_slice(&(width as i32).to_le_bytes());
    bmp.extend_from_slice(&(height as i32).to_le_bytes());
    bmp.extend_from_slice(&1u16.to_le_bytes());
    bmp.extend_from_slice(&32u16.to_le_bytes());
    bmp.extend_from_slice(&0u32.to_le_bytes());
    bmp.extend_from_slice(&image_size.to_le_bytes());
    bmp.extend_from_slice(&[0; 16]);

    let row_size = width as usize * 4;

    // BMP rows are stored bottom-up.
    for row in (0..height as usize).rev() {
        let start = row * row_size;
        bmp.extend_from_slice(&pixels[start..start + row_size]);
    }

    match std::fs::write("scout_ant.bmp", bmp) {
        Ok(_) => println!("Saved scout_ant.bmp"),
        Err(e) => eprintln!("Could not save screenshot: {e}"),
    }
}

fn main() -> Result<(), String> {
    let sdl = sdl2::init()?;
    let video = sdl.video()?;

    let window = video
        .window("Scout Ant - Rust", 800, 800)
        .position_centered()
        .resizable()
        .build()
        .map_err(|e| e.to_string())?;

    let mut canvas = window
        .into_canvas()
        .accelerated()
        .present_vsync()
        .build()
        .map_err(|e| e.to_string())?;

    let mut events = sdl.event_pump()?;
    let mut ant = ScoutAnt::new();

    let mut last_stats = Instant::now();
    let mut last_steps = 0u64;
    let mut actual_sps = 0u64;

    'running: loop {
        for event in events.poll_iter() {
            match event {
                Event::Quit { .. } => break 'running,

                Event::KeyDown {
                    keycode: Some(key),
                    repeat: false,
                    ..
                } => match key {
                    Keycode::Escape => break 'running,

                    Keycode::Space => {
                        ant.paused = !ant.paused;
                    }

                    Keycode::Right | Keycode::Period => {
                        if ant.paused {
                            ant.advance(1);
                            ant.visible_ema = None;
                        }
                    }

                    Keycode::R => ant.reset(),

                    Keycode::E => {
                        ant.adaptive = !ant.adaptive;
                        ant.visible_ema = None;
                    }

                    Keycode::Up if !ant.adaptive => {
                        ant.speed =
                            (ant.speed * 2.0).clamp(1.0, MAX_SPEED);
                    }

                    Keycode::Down if !ant.adaptive => {
                        ant.speed =
                            (ant.speed / 2.0).clamp(1.0, MAX_SPEED);
                    }

                    Keycode::S => save_bmp(&mut canvas),

                    Keycode::F11 => {
                        let fullscreen =
                            canvas.window().fullscreen_state();

                        let next =
                            if fullscreen == sdl2::video::FullscreenType::Off {
                                sdl2::video::FullscreenType::Desktop
                            } else {
                                sdl2::video::FullscreenType::Off
                            };

                        let _ = canvas.window_mut().set_fullscreen(next);
                    }

                    _ => {}
                },

                _ => {}
            }
        }

        let (screen_w, screen_h) =
            canvas.output_size().unwrap_or((800, 800));

        if !ant.paused {
            let mut before = Vec::new();
            let (mut sw, mut sh) = (0usize, 0usize);

            if ant.adaptive {
                sw = ((screen_w / 7) as usize).clamp(64, 256);
                sh = ((screen_h / 7) as usize).clamp(64, 256);
                before = ant.sample(sw, sh);
            }

            let count = ant.speed.floor().max(1.0) as usize;
            ant.advance(count);

            if ant.adaptive {
                let after = ant.sample(sw, sh);

                let changed = before.iter()
                    .zip(after.iter())
                    .filter(|(a, b)| a != b)
                    .count();

                ant.adapt(changed as f64 / before.len() as f64);
            }
        }

        let vs = ant.view_size();
        let x0 = ant.view_x();
        let y0 = ant.view_y();

        canvas.set_draw_color(PALETTE[0]);
        canvas.clear();

        for py in 0..screen_h {
            let gy = y0 + (py as usize * vs / screen_h as usize) as i32;

            if gy < 0 || gy >= ant.h as i32 {
                continue;
            }

            for px in 0..screen_w {
                let gx = x0 + (px as usize * vs / screen_w as usize) as i32;

                if gx < 0 || gx >= ant.w as i32 {
                    continue;
                }

                let color = ant.grid[
                    gy as usize * ant.w + gx as usize
                ] as usize;

                canvas.set_draw_color(PALETTE[color]);
                let _ = canvas.draw_point((px as i32, py as i32));
            }
        }

        let ant_px =
            (ant.x as i32 - x0) * screen_w as i32 / vs as i32;

        let ant_py =
            (ant.y as i32 - y0) * screen_h as i32 / vs as i32;

        canvas.set_draw_color(Color::RGB(0, 0, 0));

        let _ = canvas.fill_rect(Rect::new(
            ant_px - 2,
            ant_py - 2,
            5,
            5,
        ));

        if last_stats.elapsed().as_millis() >= 500 {
            let elapsed = last_stats.elapsed().as_secs_f64();

            actual_sps =
                ((ant.steps - last_steps) as f64 / elapsed) as u64;

            last_steps = ant.steps;
            last_stats = Instant::now();
        }

        let title = format!(
            "Scout Ant Rust | Steps: {} | {} steps/s | Puddle: {}x{} | {} | {}",
            ant.steps,
            actual_sps,
            ant.puddle_w(),
            ant.puddle_h(),
            if ant.paused { "PAUSED" } else { "RUNNING" },
            if ant.adaptive { "AUTO" } else { "MANUAL" }
        );

        let _ = canvas.window_mut().set_title(&title);

        canvas.present();
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn initial_state_is_correct() {
        let ant = ScoutAnt::new();

        assert_eq!(ant.w, 256);
        assert_eq!(ant.h, 256);
        assert_eq!(ant.x, 128);
        assert_eq!(ant.y, 128);
        assert_eq!(ant.dir, 0);
        assert_eq!(ant.steps, 0);
        assert!(ant.grid.iter().all(|&c| c == 0));
    }

    #[test]
    fn first_step_changes_current_cell_and_turns_left() {
        let mut ant = ScoutAnt::new();

        ant.step();

        assert_eq!(ant.grid[128 * 256 + 128], 1);
        assert_eq!((ant.x, ant.y), (128, 127));
        assert_eq!(ant.dir, 3);
    }

    #[test]
    fn four_colors_cycle_back_to_red() {
        let mut ant = ScoutAnt::new();
        let index = 128 * 256 + 128;

        for _ in 0..4 {
            ant.grid[index] = (ant.grid[index] + 1) & 3;
        }

        assert_eq!(ant.grid[index], 0);
    }

    #[test]
    fn expansion_preserves_existing_cells() {
        let mut ant = ScoutAnt::new();

        ant.grid[128 * 256 + 128] = 3;
        ant.expand();

        assert_eq!(ant.w, 512);
        assert_eq!(ant.h, 512);
        assert_eq!(ant.x, 256);
        assert_eq!(ant.y, 256);
        assert_eq!(ant.grid[256 * 512 + 256], 3);
    }
}
