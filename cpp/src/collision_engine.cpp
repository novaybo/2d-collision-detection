#include "collision/collision_engine.hpp"

namespace collision {

CollisionEngine::CollisionEngine(double cellSize) : hash_(cellSize) {}

std::vector<CollisionPair> CollisionEngine::detectBruteForce() const {
    std::vector<CollisionPair> pairs;
    forEachBruteForce([&pairs](int a, int b) { pairs.push_back({a, b}); });
    return pairs;
}

std::vector<CollisionPair> CollisionEngine::detectBroadPhase() {
    std::vector<CollisionPair> pairs;
    forEachBroadPhase([&pairs](int a, int b) { pairs.push_back({a, b}); });
    return pairs;
}

} // namespace collision
