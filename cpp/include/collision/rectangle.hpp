#pragma once

#include "collision/shape.hpp"

namespace collision {

/// Axis-aligned rectangle centred on (x, y).
class Rectangle final : public Shape {
public:
    Rectangle(int id, double x, double y, double width, double height);

    double width() const noexcept { return width_; }
    double height() const noexcept { return height_; }

    AABB aabb() const override;
    bool intersects(const Shape& other) const override;
    bool intersectsCircle(const Circle& other) const override;
    bool intersectsRectangle(const Rectangle& other) const override;

private:
    double width_;
    double height_;
};

} // namespace collision
