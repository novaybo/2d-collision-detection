#pragma once

namespace collision {

/// Axis-aligned bounding box. Edges are inclusive: two boxes that only
/// touch on an edge or corner count as overlapping.
struct AABB {
    double minX = 0.0;
    double minY = 0.0;
    double maxX = 0.0;
    double maxY = 0.0;

    double width() const noexcept { return maxX - minX; }
    double height() const noexcept { return maxY - minY; }

    bool overlaps(const AABB& other) const noexcept {
        return minX <= other.maxX && maxX >= other.minX &&
               minY <= other.maxY && maxY >= other.minY;
    }
};

} // namespace collision
