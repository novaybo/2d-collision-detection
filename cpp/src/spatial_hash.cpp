#include "collision/spatial_hash.hpp"

#include <cmath>
#include <stdexcept>

namespace collision {

SpatialHash::SpatialHash(double cellSize)
    : cellSize_(cellSize), invCellSize_(1.0 / cellSize) {
    if (!(cellSize > 0.0)) {
        throw std::invalid_argument("SpatialHash: cellSize must be positive");
    }
}

void SpatialHash::clear() {
    cells_.clear();
    entries_ = 0;
}

void SpatialHash::reserve(std::size_t expectedShapes) {
    cells_.reserve(expectedShapes);
}

void SpatialHash::insert(const AABB& box, int id) {
    const int x0 = cellX(box.minX);
    const int x1 = cellX(box.maxX);
    const int y0 = cellY(box.minY);
    const int y1 = cellY(box.maxY);

    for (int cx = x0; cx <= x1; ++cx) {
        for (int cy = y0; cy <= y1; ++cy) {
            cells_[keyFor(cx, cy)].push_back(id);
            ++entries_;
        }
    }
}

int SpatialHash::cellX(double x) const noexcept {
    return static_cast<int>(std::floor(x * invCellSize_));
}

int SpatialHash::cellY(double y) const noexcept {
    return static_cast<int>(std::floor(y * invCellSize_));
}

std::uint64_t SpatialHash::keyFor(int cx, int cy) noexcept {
    const std::uint64_t high = static_cast<std::uint32_t>(cx);
    const std::uint64_t low = static_cast<std::uint32_t>(cy);
    return (high << 32) | low;
}

const std::vector<int>* SpatialHash::bucket(std::uint64_t key) const noexcept {
    const auto it = cells_.find(key);
    return it == cells_.end() ? nullptr : &it->second;
}

} // namespace collision
