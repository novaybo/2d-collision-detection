#pragma once

#include "collision/aabb.hpp"

namespace collision {

class Circle;
class Rectangle;

/// Abstract base class for every collidable primitive.
///
/// Double dispatch is implemented with overloads: a virtual
/// `intersects(const Shape&)` forwards to `intersectsCircle` /
/// `intersectsRectangle` on the *other* object, so the concrete pair
/// (Circle,Circle), (Circle,Rectangle), ... is resolved at run time
/// without a visitor.
class Shape {
public:
    Shape(int id, double x, double y) noexcept : id_(id), x_(x), y_(y) {}
    virtual ~Shape() = default;

    int id() const noexcept { return id_; }
    double x() const noexcept { return x_; }
    double y() const noexcept { return y_; }

    /// Move the shape. Used by the interactive viewer; the broad phase
    /// rebuilds its grid every pass, so no cached state needs updating.
    void setPosition(double x, double y) noexcept {
        x_ = x;
        y_ = y;
    }

    /// Bounding box in world space (used by the broad phase).
    virtual AABB aabb() const = 0;

    /// Narrow-phase test. Dispatches on the dynamic type of `other`.
    virtual bool intersects(const Shape& other) const = 0;
    virtual bool intersectsCircle(const Circle& other) const = 0;
    virtual bool intersectsRectangle(const Rectangle& other) const = 0;

protected:
    int id_;
    double x_;
    double y_;
};

} // namespace collision
