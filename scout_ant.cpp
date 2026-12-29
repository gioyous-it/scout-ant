
#include <SDL.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <vector>

constexpr int INITIAL_SIZE = 256;
constexpr int WINDOW_SIZE = 800;
constexpr double INITIAL_SPEED = 50.0;
constexpr double MIN_ADAPTIVE_SPEED = 25.0;
constexpr double MAX_SPEED = 150000.0;
constexpr double TARGET_CHANGE = 0.006;

constexpr std::array<int, 4> DX{0, 1, 0, -1};
constexpr std::array<int, 4> DY{-1, 0, 1, 0};

struct ScoutAnt {
    int w = INITIAL_SIZE;
    int h = INITIAL_SIZE;
    std::vector<uint8_t> grid;

    int x = INITIAL_SIZE / 2;
    int y = INITIAL_SIZE / 2;
    int dir = 0;

    int minX = INITIAL_SIZE / 2;
    int maxX = INITIAL_SIZE / 2;
    int minY = INITIAL_SIZE / 2;
    int maxY = INITIAL_SIZE / 2;

    uint64_t steps = 0;

    double speed = INITIAL_SPEED;
    double visibleEMA = -1.0;
    bool paused = false;
    bool adaptive = true;

    ScoutAnt() : grid(INITIAL_SIZE * INITIAL_SIZE, 0) {}

    void reset() {
        w = h = INITIAL_SIZE;
        grid.assign(w * h, 0);

        x = y = w / 2;
        minX = maxX = x;
        minY = maxY = y;
        dir = 0;

        steps = 0;
        speed = INITIAL_SPEED;
        visibleEMA = -1.0;
    }

    void expand() {
        const int oldW = w;
        const int oldH = h;
        const int newW = oldW * 2;
        const int newH = oldH * 2;

        std::vector<uint8_t> next(
            static_cast<size_t>(newW) * newH, 0
        );

        const int ox = oldW / 2;
        const int oy = oldH / 2;

        for (int row = 0; row < oldH; ++row) {
            std::copy_n(
                grid.begin() + static_cast<size_t>(row) * oldW,
                oldW,
                next.begin() + static_cast<size_t>(row + oy) * newW + ox
            );
        }

        grid.swap(next);
        w = newW;
        h = newH;

        x += ox;
        y += oy;
        minX += ox;
        maxX += ox;
        minY += oy;
        maxY += oy;
    }

    void step() {
        if (x <= 2 || x >= w - 3 || y <= 2 || y >= h - 3)
            expand();

        const size_t current = static_cast<size_t>(y) * w + x;

        // 1. Change the cell underneath the ant.
        grid[current] = (grid[current] + 1) & 3;

        // 2. Move forward.
        x += DX[dir];
        y += DY[dir];

        minX = std::min(minX, x);
        maxX = std::max(maxX, x);
        minY = std::min(minY, y);
        maxY = std::max(maxY, y);

        // 3. Inspect the destination cell and turn.
        const uint8_t color = grid[static_cast<size_t>(y) * w + x];

        if (color == 0)
            dir = (dir + 3) & 3;
        else if (color == 1)
            dir = (dir + 1) & 3;
        else if (color == 3)
            dir = (dir + 2) & 3;
    }

    void advance(int count) {
        for (int i = 0; i < count; ++i)
            step();

        steps += static_cast<uint64_t>(count);
    }

    int puddleW() const { return maxX - minX + 1; }
    int puddleH() const { return maxY - minY + 1; }

    int viewSize() const {
        return std::max(
            16,
            static_cast<int>(
                std::floor(std::max(puddleW(), puddleH()) * 1.25)
            )
        );
    }

    int viewX() const {
        return (minX + maxX) / 2 - viewSize() / 2;
    }

    int viewY() const {
        return (minY + maxY) / 2 - viewSize() / 2;
    }

    std::vector<uint8_t> sample(int sw, int sh) const {
        std::vector<uint8_t> result(
            static_cast<size_t>(sw) * sh, 0
        );

        const int vs = viewSize();
        const int x0 = viewX();
        const int y0 = viewY();

        for (int sy = 0; sy < sh; ++sy) {
            const int gy = y0 + sy * vs / sh;
            if (gy < 0 || gy >= h) continue;

            for (int sx = 0; sx < sw; ++sx) {
                const int gx = x0 + sx * vs / sw;

                if (gx >= 0 && gx < w) {
                    result[static_cast<size_t>(sy) * sw + sx] =
                        grid[static_cast<size_t>(gy) * w + gx];
                }
            }
        }

        const int ax = (x - x0) * sw / vs;
        const int ay = (y - y0) * sh / vs;

        if (ax >= 0 && ax < sw && ay >= 0 && ay < sh)
            result[static_cast<size_t>(ay) * sw + ax] = 4;

        return result;
    }

    void adapt(double changedFraction) {
        if (visibleEMA < 0)
            visibleEMA = changedFraction;
        else
            visibleEMA = visibleEMA * 0.72 + changedFraction * 0.28;

        double factor = 1.0;

        if (visibleEMA < TARGET_CHANGE * 0.70) {
            const double ratio =
                TARGET_CHANGE /
                std::max(visibleEMA, TARGET_CHANGE * 0.08);

            factor = std::clamp(std::sqrt(ratio), 1.0, 1.30);
        }
        else if (visibleEMA > TARGET_CHANGE * 1.40) {
            factor = std::clamp(
                std::sqrt(TARGET_CHANGE / visibleEMA),
                0.72, 1.0
            );
        }

        speed = std::clamp(
            speed * factor,
            MIN_ADAPTIVE_SPEED,
            MAX_SPEED
        );
    }
};

constexpr SDL_Color PALETTE[4] = {
    {255, 0, 0, 255},
    {255, 255, 0, 255},
    {0, 200, 0, 255},
    {0, 100, 255, 255}
};

void saveBMP(SDL_Renderer* renderer) {
    SDL_Surface* surface = SDL_CreateRGBSurfaceWithFormat(
        0, WINDOW_SIZE, WINDOW_SIZE, 32, SDL_PIXELFORMAT_ARGB8888
    );

    if (!surface) {
        std::cerr << "Could not create screenshot surface\n";
        return;
    }

    if (SDL_RenderReadPixels(
            renderer, nullptr, SDL_PIXELFORMAT_ARGB8888,
            surface->pixels, surface->pitch
        ) == 0) {
        if (SDL_SaveBMP(surface, "scout_ant.bmp") == 0)
            std::cout << "Saved scout_ant.bmp\n";
        else
            std::cerr << SDL_GetError() << '\n';
    }

    SDL_FreeSurface(surface);
}

int main() {
    if (SDL_Init(SDL_INIT_VIDEO) != 0) {
        std::cerr << SDL_GetError() << '\n';
        return 1;
    }

    SDL_Window* window = SDL_CreateWindow(
        "Scout Ant - C++",
        SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        WINDOW_SIZE, WINDOW_SIZE,
        SDL_WINDOW_RESIZABLE
    );

    if (!window) {
        std::cerr << SDL_GetError() << '\n';
        SDL_Quit();
        return 1;
    }

    SDL_Renderer* renderer = SDL_CreateRenderer(
        window, -1,
        SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC
    );

    if (!renderer) {
        renderer = SDL_CreateRenderer(window, -1, 0);
    }

    if (!renderer) {
        std::cerr << SDL_GetError() << '\n';
        SDL_DestroyWindow(window);
        SDL_Quit();
        return 1;
    }

    ScoutAnt ant;
    bool running = true;

    uint64_t lastSteps = 0;
    uint64_t actualSPS = 0;
    Uint32 lastStats = SDL_GetTicks();

    while (running) {
        SDL_Event event;

        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT)
                running = false;

            if (event.type == SDL_KEYDOWN && !event.key.repeat) {
                switch (event.key.keysym.sym) {
                    case SDLK_ESCAPE:
                        running = false;
                        break;

                    case SDLK_SPACE:
                        ant.paused = !ant.paused;
                        break;

                    case SDLK_RIGHT:
                    case SDLK_PERIOD:
                        if (ant.paused) {
                            ant.advance(1);
                            ant.visibleEMA = -1.0;
                        }
                        break;

                    case SDLK_r:
                        ant.reset();
                        break;

                    case SDLK_e:
                        ant.adaptive = !ant.adaptive;
                        ant.visibleEMA = -1.0;
                        break;

                    case SDLK_UP:
                        if (!ant.adaptive)
                            ant.speed = std::clamp(
                                ant.speed * 2.0, 1.0, MAX_SPEED
                            );
                        break;

                    case SDLK_DOWN:
                        if (!ant.adaptive)
                            ant.speed = std::clamp(
                                ant.speed / 2.0, 1.0, MAX_SPEED
                            );
                        break;

                    case SDLK_s:
                        saveBMP(renderer);
                        break;

                    case SDLK_F11:
                        SDL_SetWindowFullscreen(
                            window,
                            SDL_GetWindowFlags(window) &
                            SDL_WINDOW_FULLSCREEN_DESKTOP
                                ? 0
                                : SDL_WINDOW_FULLSCREEN_DESKTOP
                        );
                        break;
                }
            }
        }

        int screenW, screenH;
        SDL_GetRendererOutputSize(renderer, &screenW, &screenH);

        if (!ant.paused) {
            std::vector<uint8_t> before;
            int sw = 0, sh = 0;

            if (ant.adaptive) {
                sw = std::clamp(screenW / 7, 64, 256);
                sh = std::clamp(screenH / 7, 64, 256);
                before = ant.sample(sw, sh);
            }

            const int count = std::max(
                1, static_cast<int>(ant.speed)
            );

            ant.advance(count);

            if (ant.adaptive) {
                const auto after = ant.sample(sw, sh);
                size_t changed = 0;

                for (size_t i = 0; i < before.size(); ++i)
                    if (before[i] != after[i]) ++changed;

                ant.adapt(
                    static_cast<double>(changed) / before.size()
                );
            }
        }

        const int vs = ant.viewSize();
        const int x0 = ant.viewX();
        const int y0 = ant.viewY();

        SDL_SetRenderDrawColor(renderer, 255, 0, 0, 255);
        SDL_RenderClear(renderer);

        for (int py = 0; py < screenH; ++py) {
            const int gy = y0 + py * vs / screenH;
            if (gy < 0 || gy >= ant.h) continue;

            for (int px = 0; px < screenW; ++px) {
                const int gx = x0 + px * vs / screenW;
                if (gx < 0 || gx >= ant.w) continue;

                const uint8_t color =
                    ant.grid[static_cast<size_t>(gy) * ant.w + gx];

                const SDL_Color c = PALETTE[color];
                SDL_SetRenderDrawColor(
                    renderer, c.r, c.g, c.b, c.a
                );
                SDL_RenderDrawPoint(renderer, px, py);
            }
        }

        const int antPX = (ant.x - x0) * screenW / vs;
        const int antPY = (ant.y - y0) * screenH / vs;

        SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255);
        SDL_Rect marker{antPX - 2, antPY - 2, 5, 5};
        SDL_RenderFillRect(renderer, &marker);

        const Uint32 now = SDL_GetTicks();

        if (now - lastStats >= 500) {
            actualSPS = static_cast<uint64_t>(
                (ant.steps - lastSteps) * 1000.0 /
                (now - lastStats)
            );

            lastSteps = ant.steps;
            lastStats = now;
        }

        const std::string title =
            "Scout Ant C++ | Steps: " + std::to_string(ant.steps) +
            " | " + std::to_string(actualSPS) + " steps/s" +
            " | Puddle: " + std::to_string(ant.puddleW()) +
            "x" + std::to_string(ant.puddleH()) +
            " | " + (ant.paused ? "PAUSED" : "RUNNING") +
            " | " + (ant.adaptive ? "AUTO" : "MANUAL");

        SDL_SetWindowTitle(window, title.c_str());

        SDL_RenderPresent(renderer);
    }

    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}
