#pragma once

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "collision/shape.hpp"

namespace collision {

/// Parameters used to build a reproducible synthetic scene.
struct WorldConfig {
    int count = 1000;
    double size = 0.0; ///< 0 => auto (10 * sqrt(count))
    double cellSize = 16.0;
    std::uint64_t seed = 12345;
    double circleRatio = 0.5;
    double minRadius = 0.5;
    double maxRadius = 2.0;
    double minExtent = 0.5;
    double maxExtent = 3.0;
};

/// Keeps the object density roughly constant across N so the scaling
/// comparison is not dominated by world size alone.
double autoWorldSize(int count);

WorldConfig makeWorldConfig(int count, double cellSize, std::uint64_t seed);

/// Deterministic scene: shape ids are 0..count-1 (same order as the vector).
std::vector<std::unique_ptr<Shape>> generateWorld(const WorldConfig& config);

/// Binary dump shared with the Python implementation:
///   char magic[4] = "CDW1"; uint32 count;
///   per shape: uint8 type (0=circle, 1=rect), uint8 pad[3],
///              double a, double b, double c, double d
///   circle: x, y, radius, 0    rect: x, y, width, height
bool exportWorld(const std::string& path,
                 const std::vector<std::unique_ptr<Shape>>& shapes);

} // namespace collision
