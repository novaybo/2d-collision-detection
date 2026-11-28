"""Eksen-hizalı dikdörtgen (C++: src/rectangle.cpp). (x, y) merkezdir."""

from __future__ import annotations

from typing import TYPE_CHECKING

from collision.aabb import AABB
from collision.shape import Shape

if TYPE_CHECKING:
    from collision.circle import Circle


def _clamp(value: float, lo: float, hi: float) -> float:
    # std::clamp ile aynı anlam.
    if value < lo:
        return lo
    if value > hi:
        return hi
    return value


class Rectangle(Shape):
    __slots__ = ("_width", "_height")

    def __init__(self, shape_id: int, x: float, y: float, width: float, height: float) -> None:
        super().__init__(shape_id, x, y)
        self._width = width
        self._height = height

    @property
    def width(self) -> float:
        return self._width

    @property
    def height(self) -> float:
        return self._height

    def aabb(self) -> AABB:
        half_w = self._width * 0.5
        half_h = self._height * 0.5
        return AABB(self._x - half_w, self._y - half_h, self._x + half_w, self._y + half_h)

    def intersects(self, other: Shape) -> bool:
        return other.intersects_rectangle(self)

    def intersects_rectangle(self, other: Rectangle) -> bool:
        return self.aabb().overlaps(other.aabb())

    def intersects_circle(self, other: Circle) -> bool:
        half_w = self._width * 0.5
        half_h = self._height * 0.5
        cx = other._x
        cy = other._y
        closest_x = _clamp(cx, self._x - half_w, self._x + half_w)
        closest_y = _clamp(cy, self._y - half_h, self._y + half_h)
        dx = cx - closest_x
        dy = cy - closest_y
        r = other._radius
        return dx * dx + dy * dy <= r * r

    def __repr__(self) -> str:
        return (
            f"Rectangle(id={self._id}, x={self._x}, y={self._y}, "
            f"w={self._width}, h={self._height})"
        )
