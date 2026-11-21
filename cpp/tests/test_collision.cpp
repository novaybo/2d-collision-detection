#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <vector>

#include "collision/circle.hpp"
#include "collision/collision_engine.hpp"
#include "collision/rectangle.hpp"
#include "collision/world.hpp"

namespace {

int failures = 0;

#define CHECK(condition)                                                     \
    do {                                                                     \
        if (!(condition)) {                                                  \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #condition); \
            ++failures;                                                      \
        }                                                                    \
    } while (false)

void testCircleCircle() {
    collision::Circle a(0, 0.0, 0.0, 1.0);
    collision::Circle b(1, 1.5, 0.0, 1.0);
    collision::Circle c(2, 3.0, 0.0, 1.0);
    collision::Circle touching(3, 2.0, 0.0, 1.0);

    CHECK(a.intersects(b));
    CHECK(!a.intersects(c));
    CHECK(a.intersects(touching)); // exact edge contact counts
    CHECK(b.intersects(a));        // symmetric
}

void testRectangleRectangle() {
    collision::Rectangle a(0, 0.0, 0.0, 2.0, 2.0);   // [-1, 1] x [-1, 1]
    collision::Rectangle b(1, 1.5, 0.0, 2.0, 2.0);  // [0.5, 2.5]
    collision::Rectangle c(2, 4.0, 0.0, 1.0, 1.0);  // [3.5, 4.5]
    collision::Rectangle d(3, 2.0, 0.0, 2.0, 2.0);  // [1, 3] touches at x=1

    CHECK(a.intersects(b));
    CHECK(!a.intersects(c));
    CHECK(a.intersects(d));
}

void testCircleRectangle() {
    collision::Rectangle rect(0, 0.0, 0.0, 2.0, 2.0); // [-1, 1] x [-1, 1]
    collision::Circle hit(1, 1.5, 0.0, 0.6);
    collision::Circle miss(2, 2.0, 2.0, 0.5);
    collision::Circle inside(3, 0.2, 0.2, 0.1);

    CHECK(rect.intersects(hit));
    CHECK(hit.intersects(rect));
    CHECK(!rect.intersects(miss));
    CHECK(rect.intersects(inside));
}

void testSpatialHashBuckets() {
    collision::SpatialHash hash(2.0);
    hash.insert(collision::AABB{0.0, 0.0, 2.0, 2.0}, 7);

    const auto* bucket = hash.bucket(collision::SpatialHash::keyFor(0, 0));
    CHECK(bucket != nullptr);
    CHECK(bucket != nullptr && bucket->size() == 1);
    CHECK(hash.entryCount() == 4); // AABB spans 2x2 cells
    CHECK(hash.bucket(collision::SpatialHash::keyFor(5, 5)) == nullptr);
}

void testNegativeCellKeys() {
    // Negative coordinates must not alias positive cells or each other.
    CHECK(collision::SpatialHash::keyFor(-1, 0) !=
          collision::SpatialHash::keyFor(0, -1));
    CHECK(collision::SpatialHash::keyFor(-1, -1) !=
          collision::SpatialHash::keyFor(1, 1));
    CHECK(collision::SpatialHash::keyFor(-1, 0) !=
          collision::SpatialHash::keyFor(-2, 0));

    collision::SpatialHash hash(2.0);
    hash.insert(collision::AABB{-3.0, -3.0, -0.5, -0.5}, 3);
    CHECK(hash.entryCount() == 4);
    CHECK(hash.bucket(collision::SpatialHash::keyFor(-1, -1)) != nullptr);
    CHECK(hash.bucket(collision::SpatialHash::keyFor(0, 0)) == nullptr);
}

void testBruteForceMatchesHash() {
    for (std::uint64_t seed : {1ULL, 7ULL, 42ULL}) {
        auto config = collision::makeWorldConfig(700, 4.0, seed);
        auto shapes = collision::generateWorld(config);

        collision::CollisionEngine engine(config.cellSize);
        for (auto& shape : shapes) {
            engine.addShape(std::move(shape));
        }

        auto brute = engine.detectBruteForce();
        auto hash = engine.detectBroadPhase();
        std::sort(brute.begin(), brute.end());
        std::sort(hash.begin(), hash.end());

        CHECK(brute.size() == hash.size());
        CHECK(brute == hash);
    }
}

void testDenseWorld() {
    // A deliberately dense scene to exercise duplicate-cell deduplication.
    collision::WorldConfig config;
    config.count = 400;
    config.size = 60.0;
    config.cellSize = 8.0;
    config.seed = 99;

    auto shapes = collision::generateWorld(config);
    collision::CollisionEngine engine(config.cellSize);
    for (auto& shape : shapes) {
        engine.addShape(std::move(shape));
    }

    auto brute = engine.detectBruteForce();
    auto hash = engine.detectBroadPhase();
    std::sort(brute.begin(), brute.end());
    std::sort(hash.begin(), hash.end());

    CHECK(!brute.empty());
    CHECK(brute == hash);
}

} // namespace

int main() {
    testCircleCircle();
    testRectangleRectangle();
    testCircleRectangle();
    testSpatialHashBuckets();
    testNegativeCellKeys();
    testBruteForceMatchesHash();
    testDenseWorld();

    if (failures == 0) {
        std::printf("all collision tests passed\n");
        return 0;
    }
    std::printf("%d test check(s) failed\n", failures);
    return 1;
}
