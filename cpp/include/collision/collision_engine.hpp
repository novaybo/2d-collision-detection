#pragma once

#include <algorithm>
#include <cstddef>
#include <memory>
#include <utility>
#include <vector>

#include "collision/aabb.hpp"
#include "collision/shape.hpp"
#include "collision/spatial_hash.hpp"

namespace collision {

/// Pair of object indices (a < b) that collide.
struct CollisionPair {
    int a = 0;
    int b = 0;

    bool operator<(const CollisionPair& other) const noexcept {
        return a < other.a || (a == other.a && b < other.b);
    }
    bool operator==(const CollisionPair& other) const noexcept {
        return a == other.a && b == other.b;
    }
};

/// Owns the shapes and runs either the O(N^2) reference algorithm or the
/// spatial-hash broad phase followed by narrow-phase tests.
class CollisionEngine {
public:
    explicit CollisionEngine(double cellSize = 16.0);

    void reserve(std::size_t n) { shapes_.reserve(n); }

    void addShape(std::unique_ptr<Shape> shape) {
        shapes_.push_back(std::move(shape));
    }

    template <typename T, typename... Args>
    T& emplaceShape(Args&&... args) {
        auto shape = std::make_unique<T>(std::forward<Args>(args)...);
        T& ref = *shape;
        shapes_.push_back(std::move(shape));
        return ref;
    }

    std::size_t size() const noexcept { return shapes_.size(); }
    Shape& shapeAt(std::size_t i) { return *shapes_[i]; }
    const Shape& shapeAt(std::size_t i) const { return *shapes_[i]; }

    double cellSize() const noexcept { return hash_.cellSize(); }
    std::size_t hashCellCount() const noexcept { return hash_.cellCount(); }
    std::size_t hashEntryCount() const noexcept { return hash_.entryCount(); }

    /// Narrow-phase tests performed by the last broad-phase pass.
    std::size_t lastCandidateTests() const noexcept {
        return lastCandidateTests_;
    }

    /// Reference algorithm: test every unordered pair exactly once.
    template <typename OnPair>
    std::size_t forEachBruteForce(OnPair&& onPair) const;

    /// Broad phase: rebuild the spatial hash, then test only candidates.
    template <typename OnPair>
    std::size_t forEachBroadPhase(OnPair&& onPair);

    std::vector<CollisionPair> detectBruteForce() const;
    std::vector<CollisionPair> detectBroadPhase();

private:
    std::vector<std::unique_ptr<Shape>> shapes_;
    SpatialHash hash_;
    std::vector<int> stamps_;
    int stampCounter_ = 0;
    std::size_t lastCandidateTests_ = 0;
};

template <typename OnPair>
std::size_t CollisionEngine::forEachBruteForce(OnPair&& onPair) const {
    std::size_t count = 0;
    const std::size_t n = shapes_.size();
    for (std::size_t i = 0; i < n; ++i) {
        const Shape& a = *shapes_[i];
        for (std::size_t j = i + 1; j < n; ++j) {
            if (a.intersects(*shapes_[j])) {
                onPair(static_cast<int>(i), static_cast<int>(j));
                ++count;
            }
        }
    }
    return count;
}

template <typename OnPair>
std::size_t CollisionEngine::forEachBroadPhase(OnPair&& onPair) {
    const std::size_t n = shapes_.size();

    hash_.clear();
    hash_.reserve(n);
    for (std::size_t i = 0; i < n; ++i) {
        hash_.insert(shapes_[i]->aabb(), static_cast<int>(i));
    }

    if (stamps_.size() < n) {
        stamps_.assign(n, 0);
    }

    std::size_t count = 0;
    lastCandidateTests_ = 0;
    for (std::size_t i = 0; i < n; ++i) {
        if (++stampCounter_ <= 0) {
            std::fill(stamps_.begin(), stamps_.end(), 0);
            stampCounter_ = 1;
        }
        const int stamp = stampCounter_;

        const Shape& a = *shapes_[i];
        const AABB box = a.aabb();
        const int x0 = hash_.cellX(box.minX);
        const int x1 = hash_.cellX(box.maxX);
        const int y0 = hash_.cellY(box.minY);
        const int y1 = hash_.cellY(box.maxY);

        for (int cx = x0; cx <= x1; ++cx) {
            for (int cy = y0; cy <= y1; ++cy) {
                const std::vector<int>* bucket =
                    hash_.bucket(SpatialHash::keyFor(cx, cy));
                if (bucket == nullptr) {
                    continue;
                }
                for (const int j : *bucket) {
                    // Each unordered pair is considered once, when the
                    // smaller index is processed.
                    if (j <= static_cast<int>(i)) {
                        continue;
                    }
                    const std::size_t uj = static_cast<std::size_t>(j);
                    if (stamps_[uj] == stamp) {
                        continue;
                    }
                    stamps_[uj] = stamp;
                    ++lastCandidateTests_;
                    if (a.intersects(*shapes_[uj])) {
                        onPair(static_cast<int>(i), j);
                        ++count;
                    }
                }
            }
        }
    }
    return count;
}

} // namespace collision
