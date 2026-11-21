#pragma once

#include "collision/shape.hpp"

namespace collision {

/// Circle primitive centred on (x, y).
class Circle final : public Shape {
public:
    Circle(int id, double x, double y, double radius);

    double radius() const noexcept { return radius_; }

    AABB aabb() const override;
    bool intersects(const Shape& other) const override;
    bool intersectsCircle(const Circle& other) const override;
    bool intersectsRectangle(const Rectangle& other) const override;

private:
    double radius_;
};

} // namespace collision
