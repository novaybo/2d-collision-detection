// Interactive SDL2 viewer for the collision engine.
//
// The benchmark scenes are static; this app adds a thin motion layer on top
// of the same Shape/CollisionEngine classes so the broad phase can be watched
// frame by frame. Shapes bounce off the world borders and off each other, and
// every shape that took part in a collision glows for a few frames.
//
// Build:  make animate
// Run:    ./build/collision_animate --n 400
// Keys:   Space pause, H hash/brute, G grid, R reset, Esc quit

#include <SDL.h>
#include <SDL_ttf.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <random>
#include <string>
#include <vector>

#include "collision/circle.hpp"
#include "collision/collision_engine.hpp"
#include "collision/rectangle.hpp"
#include "collision/shape.hpp"

namespace {

// ---------------------------------------------------------------------------
// options
// ---------------------------------------------------------------------------

struct Options {
    int count = 400;
    int seed = 12345;
    double cellSize = 64.0;
    double worldWidth = 1600.0;
    double worldHeight = 1000.0;
    int windowWidth = 1280;
    int windowHeight = 800;
    bool hashMode = true;
    bool showGrid = true;
    int fps = 60;
    int frames = 0; // 0 => run until the window is closed
    bool headless = false;
    bool vsync = true;
    std::string shot;
};

void printUsage() {
    std::printf(
        "Kullanım: collision_animate [seçenekler]\n\n"
        "  --n <int>          nesne sayısı (varsayılan 400)\n"
        "  --seed <int>       sahne tohumu (varsayılan 12345)\n"
        "  --cell <double>    spatial-hash hücre boyutu (varsayılan 64)\n"
        "  --world <WxH>      dünya boyutu (varsayılan 1600x1000)\n"
        "  --window <WxH>     pencere boyutu (varsayılan 1280x800)\n"
        "  --mode <hash|brute> başlangıç modu (varsayılan hash)\n"
        "  --fps <int>        kare sınırı (varsayılan 60)\n"
        "  --frames <int>     N kare sonra çık (0 = sınırsız)\n"
        "  --shot <path.bmp>  son kareyi BMP olarak kaydet\n"
        "  --headless         pencere açmadan çalış (SDL dummy sürücüsü)\n"
        "  --no-vsync         vsync'i kapat\n"
        "  --no-grid          ızgarayı kapat\n"
        "  --help             bu metni göster\n\n"
        "Kontroller: Boşluk duraklat · H hash/brute · G ızgara · R sıfırla "
        "· Esc çık\n");
}

int parseInt(const char* text, const char* name) {
    char* end = nullptr;
    long value = std::strtol(text, &end, 10);
    if (end == text || *end != '\0') {
        std::fprintf(stderr, "Geçersiz %s değeri: %s\n", name, text);
        std::exit(2);
    }
    return static_cast<int>(value);
}

double parseDouble(const char* text, const char* name) {
    char* end = nullptr;
    double value = std::strtod(text, &end);
    if (end == text || *end != '\0') {
        std::fprintf(stderr, "Geçersiz %s değeri: %s\n", name, text);
        std::exit(2);
    }
    return value;
}

Options parseArgs(int argc, char** argv) {
    Options opt;
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        auto value = [&]() -> const char* {
            if (i + 1 >= argc) {
                std::fprintf(stderr, "%s için değer eksik\n", arg.c_str());
                std::exit(2);
            }
            return argv[++i];
        };

        if (arg == "--n") {
            opt.count = parseInt(value(), "n");
        } else if (arg == "--seed") {
            opt.seed = parseInt(value(), "seed");
        } else if (arg == "--cell") {
            opt.cellSize = parseDouble(value(), "cell");
        } else if (arg == "--world") {
            const char* text = value();
            if (std::sscanf(text, "%lfx%lf", &opt.worldWidth,
                            &opt.worldHeight) != 2) {
                std::fprintf(stderr, "Geçersiz --world değeri: %s\n", text);
                std::exit(2);
            }
        } else if (arg == "--window") {
            const char* text = value();
            if (std::sscanf(text, "%dx%d", &opt.windowWidth,
                            &opt.windowHeight) != 2) {
                std::fprintf(stderr, "Geçersiz --window değeri: %s\n", text);
                std::exit(2);
            }
        } else if (arg == "--mode") {
            const std::string mode = value();
            opt.hashMode = mode != "brute";
        } else if (arg == "--fps") {
            opt.fps = parseInt(value(), "fps");
        } else if (arg == "--frames") {
            opt.frames = parseInt(value(), "frames");
        } else if (arg == "--shot") {
            opt.shot = value();
        } else if (arg == "--headless") {
            opt.headless = true;
        } else if (arg == "--no-vsync") {
            opt.vsync = false;
        } else if (arg == "--no-grid") {
            opt.showGrid = false;
        } else if (arg == "--help" || arg == "-h") {
            printUsage();
            std::exit(0);
        } else {
            std::fprintf(stderr, "Bilinmeyen argüman: %s\n", arg.c_str());
            printUsage();
            std::exit(2);
        }
    }

    opt.count = std::max(1, opt.count);
    opt.worldWidth = std::max(64.0, opt.worldWidth);
    opt.worldHeight = std::max(64.0, opt.worldHeight);
    opt.windowWidth = std::max(320, opt.windowWidth);
    opt.windowHeight = std::max(240, opt.windowHeight);
    opt.cellSize = std::max(1.0, opt.cellSize);
    opt.fps = std::max(1, opt.fps);
    opt.frames = std::max(0, opt.frames);
    return opt;
}

// ---------------------------------------------------------------------------
// scene
// ---------------------------------------------------------------------------

struct Body {
    double vx = 0.0;
    double vy = 0.0;
    double radius = 0.0;  // circle
    double halfW = 0.0;   // rectangle
    double halfH = 0.0;   // rectangle
    bool circle = true;
};

struct Scene {
    collision::CollisionEngine engine;
    std::vector<Body> bodies;
    std::vector<float> glow;
    std::vector<unsigned char> hit;
    std::size_t lastCollisions = 0;
    std::size_t lastCandidates = 0;

    explicit Scene(const Options& opt) : engine(opt.cellSize) { reset(opt, 0); }

    void reset(const Options& opt, int seedOffset) {
        engine = collision::CollisionEngine(opt.cellSize);
        engine.reserve(static_cast<std::size_t>(opt.count));
        bodies.clear();
        bodies.reserve(static_cast<std::size_t>(opt.count));

        std::mt19937_64 rng(static_cast<std::uint64_t>(opt.seed) +
                            static_cast<std::uint64_t>(seedOffset));
        std::uniform_real_distribution<double> angleDist(0.0, 6.283185307179586);
        std::uniform_real_distribution<double> speedDist(70.0, 190.0);

        for (int i = 0; i < opt.count; ++i) {
            const bool circle = (i % 2) == 0;
            double radius = 0.0;
            double halfW = 0.0;
            double halfH = 0.0;
            if (circle) {
                std::uniform_real_distribution<double> sizeDist(8.0, 26.0);
                radius = sizeDist(rng);
                halfW = radius;
                halfH = radius;
            } else {
                std::uniform_real_distribution<double> wDist(14.0, 46.0);
                std::uniform_real_distribution<double> hDist(14.0, 46.0);
                halfW = wDist(rng) * 0.5;
                halfH = hDist(rng) * 0.5;
            }

            double x = 0.0;
            double y = 0.0;
            std::uniform_real_distribution<double> xDist(halfW + 1.0,
                                                         opt.worldWidth - halfW - 1.0);
            std::uniform_real_distribution<double> yDist(halfH + 1.0,
                                                         opt.worldHeight - halfH - 1.0);
            bool placed = false;
            for (int attempt = 0; attempt < 40 && !placed; ++attempt) {
                x = xDist(rng);
                y = yDist(rng);
                placed = true;
                for (std::size_t j = 0; j < bodies.size(); ++j) {
                    const Body& other = bodies[j];
                    const collision::Shape& shape = engine.shapeAt(j);
                    if (std::abs(x - shape.x()) < halfW + other.halfW + 2.0 &&
                        std::abs(y - shape.y()) < halfH + other.halfH + 2.0) {
                        placed = false;
                        break;
                    }
                }
            }

            const double angle = angleDist(rng);
            const double speed = speedDist(rng);
            Body body;
            body.vx = std::cos(angle) * speed;
            body.vy = std::sin(angle) * speed;
            body.radius = radius;
            body.halfW = halfW;
            body.halfH = halfH;
            body.circle = circle;
            bodies.push_back(body);

            if (circle) {
                engine.emplaceShape<collision::Circle>(i, x, y, radius);
            } else {
                engine.emplaceShape<collision::Rectangle>(i, x, y, halfW * 2.0,
                                                          halfH * 2.0);
            }
        }

        glow.assign(bodies.size(), 0.0f);
        hit.assign(bodies.size(), 0);
        lastCollisions = 0;
        lastCandidates = 0;
    }
};

void clampToWorld(collision::Shape& shape, const Body& body,
                  const Options& opt) {
    const double halfW = body.circle ? body.radius : body.halfW;
    const double halfH = body.circle ? body.radius : body.halfH;
    const double x = std::clamp(shape.x(), halfW, opt.worldWidth - halfW);
    const double y = std::clamp(shape.y(), halfH, opt.worldHeight - halfH);
    if (x != shape.x() || y != shape.y()) {
        shape.setPosition(x, y);
    }
}

void resolvePair(Scene& scene, const Options& opt,
                 const collision::CollisionPair& pair) {
    Body& a = scene.bodies[static_cast<std::size_t>(pair.a)];
    Body& b = scene.bodies[static_cast<std::size_t>(pair.b)];
    collision::Shape& sa = scene.engine.shapeAt(static_cast<std::size_t>(pair.a));
    collision::Shape& sb = scene.engine.shapeAt(static_cast<std::size_t>(pair.b));

    double dx = sb.x() - sa.x();
    double dy = sb.y() - sa.y();
    double distance2 = dx * dx + dy * dy;
    if (distance2 < 1e-6) {
        dx = 1.0;
        dy = 0.0;
        distance2 = 1.0;
    }
    const double inverse = 1.0 / std::sqrt(distance2);
    const double nx = dx * inverse;
    const double ny = dy * inverse;

    // Equal-mass elastic impulse along the centre-to-centre normal.
    const double va = a.vx * nx + a.vy * ny;
    const double vb = b.vx * nx + b.vy * ny;
    if (va - vb > 0.0) {
        const double delta = vb - va;
        a.vx += delta * nx;
        a.vy += delta * ny;
        b.vx -= delta * nx;
        b.vy -= delta * ny;
    }

    // Gently separate the pair so they do not stay glued together.
    const double push = 0.15;
    sa.setPosition(sa.x() - nx * push, sa.y() - ny * push);
    sb.setPosition(sb.x() + nx * push, sb.y() + ny * push);
    clampToWorld(sa, a, opt);
    clampToWorld(sb, b, opt);
}

void step(Scene& scene, const Options& opt, double dt) {
    const std::size_t n = scene.engine.size();

    for (std::size_t i = 0; i < n; ++i) {
        Body& body = scene.bodies[i];
        collision::Shape& shape = scene.engine.shapeAt(i);
        const double halfW = body.circle ? body.radius : body.halfW;
        const double halfH = body.circle ? body.radius : body.halfH;

        double x = shape.x() + body.vx * dt;
        double y = shape.y() + body.vy * dt;

        if (x - halfW < 0.0) {
            x = halfW;
            body.vx = std::abs(body.vx);
        } else if (x + halfW > opt.worldWidth) {
            x = opt.worldWidth - halfW;
            body.vx = -std::abs(body.vx);
        }
        if (y - halfH < 0.0) {
            y = halfH;
            body.vy = std::abs(body.vy);
        } else if (y + halfH > opt.worldHeight) {
            y = opt.worldHeight - halfH;
            body.vy = -std::abs(body.vy);
        }
        shape.setPosition(x, y);
    }

    std::vector<collision::CollisionPair> pairs;
    if (opt.hashMode) {
        pairs = scene.engine.detectBroadPhase();
        scene.lastCandidates = scene.engine.lastCandidateTests();
    } else {
        pairs = scene.engine.detectBruteForce();
        scene.lastCandidates = n * (n - 1) / 2;
    }
    scene.lastCollisions = pairs.size();

    for (float& value : scene.glow) {
        value *= 0.90f;
        if (value < 0.01f) {
            value = 0.0f;
        }
    }
    std::fill(scene.hit.begin(), scene.hit.end(), 0);

    for (const collision::CollisionPair& pair : pairs) {
        scene.hit[static_cast<std::size_t>(pair.a)] = 1;
        scene.hit[static_cast<std::size_t>(pair.b)] = 1;
        scene.glow[static_cast<std::size_t>(pair.a)] = 1.0f;
        scene.glow[static_cast<std::size_t>(pair.b)] = 1.0f;
        resolvePair(scene, opt, pair);
    }
}

// ---------------------------------------------------------------------------
// rendering helpers
// ---------------------------------------------------------------------------

struct View {
    double scale = 1.0;
    double offsetX = 0.0;
    double offsetY = 0.0;

    View(int width, int height, double worldWidth, double worldHeight) {
        scale = std::min(width / worldWidth, height / worldHeight);
        offsetX = (width - worldWidth * scale) * 0.5;
        offsetY = (height - worldHeight * scale) * 0.5;
    }

    double x(double worldX) const { return offsetX + worldX * scale; }
    double y(double worldY) const { return offsetY + worldY * scale; }
};

void fillCircle(SDL_Renderer* renderer, double cx, double cy, double radius) {
    if (radius < 0.5) {
        return;
    }
    const int limit = static_cast<int>(std::ceil(radius));
    for (int dy = -limit; dy <= limit; ++dy) {
        const double offset = static_cast<double>(dy);
        const double span =
            std::sqrt(std::max(0.0, radius * radius - offset * offset));
        SDL_RenderDrawLineF(renderer, static_cast<float>(cx - span),
                            static_cast<float>(cy + offset),
                            static_cast<float>(cx + span),
                            static_cast<float>(cy + offset));
    }
}

std::string trInt(long long value) {
    std::string text = std::to_string(value);
    for (int i = static_cast<int>(text.size()) - 3; i > 0; i -= 3) {
        text.insert(static_cast<std::size_t>(i), ".");
    }
    return text;
}

std::string fmt(double value, int digits) {
    char buffer[64];
    std::snprintf(buffer, sizeof(buffer), "%.*f", digits, value);
    std::string text(buffer);
    const std::size_t dot = text.find('.');
    if (dot != std::string::npos) {
        text[dot] = ',';
    }
    return text;
}

struct TextBlock {
    SDL_Texture* texture = nullptr;
    int width = 0;
    int height = 0;
};

void destroyBlock(TextBlock& block) {
    if (block.texture != nullptr) {
        SDL_DestroyTexture(block.texture);
    }
    block = TextBlock{};
}

TextBlock buildTextBlock(SDL_Renderer* renderer, TTF_Font* font,
                         const std::vector<std::string>& lines,
                         SDL_Color color, int gap = 4) {
    TextBlock block;
    if (font == nullptr || lines.empty()) {
        return block;
    }

    std::vector<SDL_Surface*> surfaces;
    int maxWidth = 0;
    int totalHeight = 0;
    for (const std::string& line : lines) {
        SDL_Surface* surface =
            TTF_RenderUTF8_Blended(font, line.c_str(), color);
        if (surface == nullptr) {
            continue;
        }
        maxWidth = std::max(maxWidth, surface->w);
        totalHeight += surface->h;
        surfaces.push_back(surface);
    }
    if (surfaces.empty()) {
        return block;
    }
    totalHeight += gap * static_cast<int>(surfaces.size() - 1);

    SDL_Surface* canvas = SDL_CreateRGBSurfaceWithFormat(
        0, maxWidth, totalHeight, 32, SDL_PIXELFORMAT_ARGB8888);
    if (canvas == nullptr) {
        for (SDL_Surface* surface : surfaces) {
            SDL_FreeSurface(surface);
        }
        return block;
    }
    SDL_FillRect(canvas, nullptr,
                 SDL_MapRGBA(canvas->format, 0, 0, 0, 0));

    int y = 0;
    for (SDL_Surface* surface : surfaces) {
        SDL_Rect destination{0, y, surface->w, surface->h};
        SDL_SetSurfaceBlendMode(surface, SDL_BLENDMODE_NONE);
        SDL_BlitSurface(surface, nullptr, canvas, &destination);
        y += surface->h + gap;
        SDL_FreeSurface(surface);
    }

    block.texture = SDL_CreateTextureFromSurface(renderer, canvas);
    block.width = maxWidth;
    block.height = totalHeight;
    SDL_FreeSurface(canvas);
    return block;
}

const char* findFont() {
    static const char* candidates[] = {
        "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/TTF/NotoSans-Regular.ttf",
        "/usr/share/fonts/gnu-free/FreeSans.ttf",
    };
    for (const char* path : candidates) {
        std::ifstream file(path);
        if (file.good()) {
            return path;
        }
    }
    return nullptr;
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------

} // namespace

int main(int argc, char** argv) {
    Options opt = parseArgs(argc, argv);

    if (opt.headless) {
        setenv("SDL_VIDEODRIVER", "dummy", 1);
    }

    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_EVENTS) != 0) {
        std::fprintf(stderr, "SDL başlatılamadı: %s\n", SDL_GetError());
        return 1;
    }

    SDL_Window* window = SDL_CreateWindow(
        "2B Çarpışma Tespiti — SDL2 Animasyon", SDL_WINDOWPOS_CENTERED,
        SDL_WINDOWPOS_CENTERED, opt.windowWidth, opt.windowHeight,
        SDL_WINDOW_SHOWN);
    if (window == nullptr) {
        std::fprintf(stderr, "Pencere oluşturulamadı: %s\n", SDL_GetError());
        SDL_Quit();
        return 1;
    }

    int flags = SDL_RENDERER_ACCELERATED;
    if (opt.vsync && !opt.headless) {
        flags |= SDL_RENDERER_PRESENTVSYNC;
    }
    SDL_Renderer* renderer = SDL_CreateRenderer(window, -1, flags);
    if (renderer == nullptr) {
        renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
    }
    if (renderer == nullptr) {
        std::fprintf(stderr, "Renderer oluşturulamadı: %s\n", SDL_GetError());
        SDL_DestroyWindow(window);
        SDL_Quit();
        return 1;
    }
    SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND);

    const bool ttfReady = TTF_Init() == 0;
    TTF_Font* font = nullptr;
    if (ttfReady) {
        if (const char* path = findFont()) {
            font = TTF_OpenFont(path, 15);
        }
    }
    if (font == nullptr) {
        std::fprintf(stderr,
                     "Uyarı: yazı tipi bulunamadı, HUD metni devre dışı.\n");
    }

    const SDL_Color colorBackground{11, 18, 32, 255};
    const SDL_Color colorGrid{30, 41, 59, 150};
    const SDL_Color colorBorder{51, 65, 85, 255};
    const SDL_Color colorCircle{79, 156, 249, 255};
    const SDL_Color colorRect{53, 196, 143, 255};
    const SDL_Color colorHit{255, 176, 32, 255};
    const SDL_Color colorText{226, 232, 240, 255};
    const SDL_Color colorMuted{148, 163, 184, 255};
    const SDL_Color colorPanel{15, 23, 42, 220};

    Scene scene(opt);
    const View view(opt.windowWidth, opt.windowHeight, opt.worldWidth,
                    opt.worldHeight);

    bool paused = false;
    int generation = 0;
    bool running = true;
    int frame = 0;

    TextBlock hud;
    TextBlock hint;
    bool hudDirty = true;
    double hudTimer = 0.0;
    double fps = 0.0;
    double frameMs = 0.0;

    if (font != nullptr) {
        hint = buildTextBlock(
            renderer, font,
            {"Boşluk duraklat · H hash/brute · G ızgara · R sıfırla · Esc çık"},
            colorMuted);
    }

    const Uint64 frequency = SDL_GetPerformanceFrequency();
    Uint64 previous = SDL_GetPerformanceCounter();
    bool shotSaved = false;

    while (running) {
        const Uint64 frameStart = SDL_GetPerformanceCounter();
        const double wallDt =
            static_cast<double>(frameStart - previous) /
            static_cast<double>(frequency);
        previous = frameStart;

        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT) {
                running = false;
            } else if (event.type == SDL_KEYDOWN) {
                switch (event.key.keysym.sym) {
                case SDLK_ESCAPE:
                    running = false;
                    break;
                case SDLK_SPACE:
                    paused = !paused;
                    hudDirty = true;
                    break;
                case SDLK_h:
                    opt.hashMode = !opt.hashMode;
                    hudDirty = true;
                    break;
                case SDLK_g:
                    opt.showGrid = !opt.showGrid;
                    break;
                case SDLK_r:
                    ++generation;
                    scene.reset(opt, generation);
                    hudDirty = true;
                    break;
                default:
                    break;
                }
            }
        }

        const double dt = opt.frames > 0
                              ? 1.0 / 60.0
                              : std::min(std::max(wallDt, 0.0), 0.05);
        if (!paused) {
            step(scene, opt, dt);
        }

        if (wallDt > 1e-9) {
            const double instant = 1.0 / wallDt;
            fps = fps <= 0.0 ? instant : fps * 0.9 + instant * 0.1;
        }

        hudTimer += dt;
        if (hudTimer >= 0.1) {
            hudTimer = 0.0;
            hudDirty = true;
        }
        if (hudDirty) {
            destroyBlock(hud);
            if (font != nullptr) {
                std::vector<std::string> lines;
                lines.push_back("2B Çarpışma Tespiti — canlı demo");
                lines.push_back(
                    "N = " + trInt(static_cast<long long>(opt.count)) +
                    "   mod = " + (opt.hashMode ? "spatial hash" : "brute force"));
                lines.push_back("FPS " +
                                (opt.headless ? std::string("headless")
                                              : fmt(fps, 1)) +
                                "   kare " + fmt(frameMs, 2) + " ms" +
                                (paused ? "   [DURAKLATILDI]" : ""));
                lines.push_back(
                    "çarpışma = " +
                    trInt(static_cast<long long>(scene.lastCollisions)) +
                    "   aday = " +
                    trInt(static_cast<long long>(scene.lastCandidates)));
                lines.push_back(
                    "hücre = " + fmt(opt.cellSize, 0) + "   dünya = " +
                    fmt(opt.worldWidth, 0) + " × " + fmt(opt.worldHeight, 0));
                hud = buildTextBlock(renderer, font, lines, colorText);
            }
            hudDirty = false;
        }

        // --- draw ---------------------------------------------------------
        SDL_SetRenderDrawColor(renderer, colorBackground.r, colorBackground.g,
                               colorBackground.b, colorBackground.a);
        SDL_RenderClear(renderer);

        if (opt.showGrid && opt.cellSize * view.scale >= 6.0) {
            SDL_SetRenderDrawColor(renderer, colorGrid.r, colorGrid.g,
                                   colorGrid.b, colorGrid.a);
            for (double x = 0.0; x <= opt.worldWidth + 1e-6;
                 x += opt.cellSize) {
                SDL_RenderDrawLineF(
                    renderer, static_cast<float>(view.x(x)),
                    static_cast<float>(view.y(0.0)),
                    static_cast<float>(view.x(x)),
                    static_cast<float>(view.y(opt.worldHeight)));
            }
            for (double y = 0.0; y <= opt.worldHeight + 1e-6;
                 y += opt.cellSize) {
                SDL_RenderDrawLineF(
                    renderer, static_cast<float>(view.x(0.0)),
                    static_cast<float>(view.y(y)),
                    static_cast<float>(view.x(opt.worldWidth)),
                    static_cast<float>(view.y(y)));
            }
        }

        SDL_SetRenderDrawColor(renderer, colorBorder.r, colorBorder.g,
                               colorBorder.b, colorBorder.a);
        SDL_FRect border{static_cast<float>(view.x(0.0)),
                         static_cast<float>(view.y(0.0)),
                         static_cast<float>(opt.worldWidth * view.scale),
                         static_cast<float>(opt.worldHeight * view.scale)};
        SDL_RenderDrawRectF(renderer, &border);

        for (std::size_t i = 0; i < scene.engine.size(); ++i) {
            const Body& body = scene.bodies[i];
            const collision::Shape& shape = scene.engine.shapeAt(i);
            const float glow = scene.glow[i];
            const double cx = view.x(shape.x());
            const double cy = view.y(shape.y());

            if (body.circle) {
                const double radius = body.radius * view.scale;
                if (glow > 0.03f) {
                    const Uint8 alpha = static_cast<Uint8>(
                        std::clamp(40.0 + 180.0 * glow, 0.0, 255.0));
                    SDL_SetRenderDrawColor(renderer, colorHit.r, colorHit.g,
                                           colorHit.b, alpha);
                    fillCircle(renderer, cx, cy, radius + 4.0 * glow);
                }
                SDL_SetRenderDrawColor(renderer, colorCircle.r, colorCircle.g,
                                       colorCircle.b, colorCircle.a);
                fillCircle(renderer, cx, cy, radius);
            } else {
                const double width = body.halfW * 2.0 * view.scale;
                const double height = body.halfH * 2.0 * view.scale;
                if (glow > 0.03f) {
                    const double pad = 4.0 * glow;
                    const Uint8 alpha = static_cast<Uint8>(
                        std::clamp(40.0 + 180.0 * glow, 0.0, 255.0));
                    SDL_SetRenderDrawColor(renderer, colorHit.r, colorHit.g,
                                           colorHit.b, alpha);
                    SDL_FRect halo{
                        static_cast<float>(cx - width * 0.5 - pad),
                        static_cast<float>(cy - height * 0.5 - pad),
                        static_cast<float>(width + pad * 2.0),
                        static_cast<float>(height + pad * 2.0)};
                    SDL_RenderFillRectF(renderer, &halo);
                }
                SDL_SetRenderDrawColor(renderer, colorRect.r, colorRect.g,
                                       colorRect.b, colorRect.a);
                SDL_FRect rect{static_cast<float>(cx - width * 0.5),
                               static_cast<float>(cy - height * 0.5),
                               static_cast<float>(width),
                               static_cast<float>(height)};
                SDL_RenderFillRectF(renderer, &rect);
            }
        }

        if (hud.texture != nullptr) {
            SDL_SetRenderDrawColor(renderer, colorPanel.r, colorPanel.g,
                                   colorPanel.b, colorPanel.a);
            SDL_FRect panel{14.0f, 14.0f,
                            static_cast<float>(hud.width + 28),
                            static_cast<float>(hud.height + 24)};
            SDL_RenderFillRectF(renderer, &panel);
            SDL_Rect destination{28, 26, hud.width, hud.height};
            SDL_RenderCopy(renderer, hud.texture, nullptr, &destination);
        }

        if (hint.texture != nullptr) {
            const int x = 18;
            const int y = opt.windowHeight - hint.height - 14;
            SDL_SetRenderDrawColor(renderer, colorPanel.r, colorPanel.g,
                                   colorPanel.b, 200);
            SDL_FRect panel{static_cast<float>(x - 10),
                            static_cast<float>(y - 8),
                            static_cast<float>(hint.width + 20),
                            static_cast<float>(hint.height + 16)};
            SDL_RenderFillRectF(renderer, &panel);
            SDL_Rect destination{x, y, hint.width, hint.height};
            SDL_RenderCopy(renderer, hint.texture, nullptr, &destination);
        }

        const Uint64 drawEnd = SDL_GetPerformanceCounter();
        const double measuredMs =
            static_cast<double>(drawEnd - frameStart) * 1000.0 /
            static_cast<double>(frequency);
        frameMs = frameMs <= 0.0 ? measuredMs : frameMs * 0.9 + measuredMs * 0.1;

        const bool lastFrame = opt.frames > 0 && frame + 1 >= opt.frames;
        if (lastFrame && !opt.shot.empty() && !shotSaved) {
            SDL_Surface* surface = SDL_CreateRGBSurfaceWithFormat(
                0, opt.windowWidth, opt.windowHeight, 32,
                SDL_PIXELFORMAT_ARGB8888);
            if (surface != nullptr &&
                SDL_RenderReadPixels(renderer, nullptr,
                                     SDL_PIXELFORMAT_ARGB8888,
                                     surface->pixels, surface->pitch) == 0) {
                SDL_SaveBMP(surface, opt.shot.c_str());
                std::printf("Kare kaydedildi: %s\n", opt.shot.c_str());
                shotSaved = true;
            }
            if (surface != nullptr) {
                SDL_FreeSurface(surface);
            }
        }

        SDL_RenderPresent(renderer);
        ++frame;

        if (lastFrame) {
            running = false;
        } else if (opt.frames == 0 || !opt.headless) {
            const double spent =
                static_cast<double>(SDL_GetPerformanceCounter() - frameStart) /
                static_cast<double>(frequency);
            const double target = 1.0 / static_cast<double>(opt.fps);
            if (spent < target) {
                SDL_Delay(static_cast<Uint32>((target - spent) * 1000.0));
            }
        }
    }

    destroyBlock(hud);
    destroyBlock(hint);
    if (font != nullptr) {
        TTF_CloseFont(font);
    }
    if (ttfReady) {
        TTF_Quit();
    }
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();

    return 0;
}
