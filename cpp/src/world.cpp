#include "collision/world.hpp"

#include <cmath>
#include <fstream>
#include <random>
#include <stdexcept>

#include "collision/circle.hpp"
#include "collision/rectangle.hpp"

namespace collision {

double autoWorldSize(int count) {
    const double n = count > 0 ? static_cast<double>(count) : 1.0;
    return 10.0 * std::sqrt(n);
}

WorldConfig makeWorldConfig(int count, double cellSize, std::uint64_t seed) {
    WorldConfig config;
    config.count = count;
    config.cellSize = cellSize;
    config.seed = seed;
    config.size = autoWorldSize(count);
    return config;
}

std::vector<std::unique_ptr<Shape>> generateWorld(const WorldConfig& config) {
    if (config.count < 0) {
        throw std::invalid_argument("generateWorld: count must be >= 0");
    }

    const double size =
        config.size > 0.0 ? config.size : autoWorldSize(config.count);

    std::mt19937_64 rng(config.seed);
    std::uniform_real_distribution<double> position(0.0, size);
    std::uniform_real_distribution<double> radius(config.minRadius,
                                                  config.maxRadius);
    std::uniform_real_distribution<double> extent(config.minExtent,
                                                  config.maxExtent);
    std::uniform_real_distribution<double> coin(0.0, 1.0);

    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.reserve(static_cast<std::size_t>(config.count));

    for (int i = 0; i < config.count; ++i) {
        const double x = position(rng);
        const double y = position(rng);
        if (coin(rng) < config.circleRatio) {
            shapes.push_back(std::make_unique<Circle>(i, x, y, radius(rng)));
        } else {
            shapes.push_back(std::make_unique<Rectangle>(i, x, y, extent(rng),
                                                         extent(rng)));
        }
    }
    return shapes;
}

bool exportWorld(const std::string& path,
                 const std::vector<std::unique_ptr<Shape>>& shapes) {
    std::ofstream out(path, std::ios::binary);
    if (!out) {
        return false;
    }

    const char magic[4] = {'C', 'D', 'W', '1'};
    out.write(magic, sizeof(magic));

    const std::uint32_t count = static_cast<std::uint32_t>(shapes.size());
    out.write(reinterpret_cast<const char*>(&count), sizeof(count));

    for (const auto& shape : shapes) {
        std::uint8_t type = 0;
        std::uint8_t pad[3] = {0, 0, 0};
        double a = 0.0;
        double b = 0.0;
        double c = 0.0;
        double d = 0.0;

        if (const auto* circle = dynamic_cast<const Circle*>(shape.get())) {
            type = 0;
            a = circle->x();
            b = circle->y();
            c = circle->radius();
        } else if (const auto* rect =
                       dynamic_cast<const Rectangle*>(shape.get())) {
            type = 1;
            a = rect->x();
            b = rect->y();
            c = rect->width();
            d = rect->height();
        } else {
            return false;
        }

        out.write(reinterpret_cast<const char*>(&type), sizeof(type));
        out.write(reinterpret_cast<const char*>(pad), sizeof(pad));
        out.write(reinterpret_cast<const char*>(&a), sizeof(a));
        out.write(reinterpret_cast<const char*>(&b), sizeof(b));
        out.write(reinterpret_cast<const char*>(&c), sizeof(c));
        out.write(reinterpret_cast<const char*>(&d), sizeof(d));
    }

    return static_cast<bool>(out);
}

} // namespace collision
