#pragma once

#include <cstddef>
#include <cstdint>
#include <unordered_map>
#include <vector>

#include "collision/aabb.hpp"

namespace collision {

/// Uniform grid used as the broad phase.
///
/// Every object is registered in each cell its AABB touches. Two objects
/// whose AABBs overlap are guaranteed to share at least one cell, so the
/// neighbour query is complete (no false negatives).
class SpatialHash {
public:
    explicit SpatialHash(double cellSize);

    void clear();
    void reserve(std::size_t expectedShapes);

    /// Insert an object id into all cells covered by `box`.
    void insert(const AABB& box, int id);

    int cellX(double x) const noexcept;
    int cellY(double y) const noexcept;

    /// Pack a cell coordinate pair into a single 64-bit key.
    static std::uint64_t keyFor(int cx, int cy) noexcept;

    /// Bucket for `key`, or nullptr when the cell is empty.
    const std::vector<int>* bucket(std::uint64_t key) const noexcept;

    double cellSize() const noexcept { return cellSize_; }
    std::size_t cellCount() const noexcept { return cells_.size(); }
    std::size_t entryCount() const noexcept { return entries_; }

private:
    double cellSize_;
    double invCellSize_;
    std::unordered_map<std::uint64_t, std::vector<int>> cells_;
    std::size_t entries_ = 0;
};

} // namespace collision
