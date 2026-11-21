#include "collision/circle.hpp"

#include "collision/rectangle.hpp"

namespace collision {

Circle::Circle(int id, double x, double y, double radius)
    : Shape(id, x, y), radius_(radius) {}

AABB Circle::aabb() const {
    return AABB{x_ - radius_, y_ - radius_, x_ + radius_, y_ + radius_};
}

bool Circle::intersects(const Shape& other) const {
    return other.intersectsCircle(*this);
}

bool Circle::intersectsCircle(const Circle& other) const {
    const double dx = x_ - other.x_;
    const double dy = y_ - other.y_;
    const double reach = radius_ + other.radius_;
    return dx * dx + dy * dy <= reach * reach;
}

bool Circle::intersectsRectangle(const Rectangle& other) const {
    // Delegating lets Rectangle own the closest-point computation.
    return other.intersectsCircle(*this);
}

} // namespace collision
