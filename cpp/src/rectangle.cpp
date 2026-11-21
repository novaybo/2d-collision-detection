#include "collision/rectangle.hpp"

#include <algorithm>

#include "collision/circle.hpp"

namespace collision {

Rectangle::Rectangle(int id, double x, double y, double width, double height)
    : Shape(id, x, y), width_(width), height_(height) {}

AABB Rectangle::aabb() const {
    const double halfW = width_ * 0.5;
    const double halfH = height_ * 0.5;
    return AABB{x_ - halfW, y_ - halfH, x_ + halfW, y_ + halfH};
}

bool Rectangle::intersects(const Shape& other) const {
    return other.intersectsRectangle(*this);
}

bool Rectangle::intersectsRectangle(const Rectangle& other) const {
    return aabb().overlaps(other.aabb());
}

bool Rectangle::intersectsCircle(const Circle& other) const {
    const double halfW = width_ * 0.5;
    const double halfH = height_ * 0.5;

    const double closestX = std::clamp(other.x(), x_ - halfW, x_ + halfW);
    const double closestY = std::clamp(other.y(), y_ - halfH, y_ + halfH);

    const double dx = other.x() - closestX;
    const double dy = other.y() - closestY;
    return dx * dx + dy * dy <= other.radius() * other.radius();
}

} // namespace collision
