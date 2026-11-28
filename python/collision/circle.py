"""Daire (C++: src/circle.cpp)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from collision.aabb import AABB
from collision.shape import Shape

if TYPE_CHECKING:
    from collision.rectangle import Rectangle


class Circle(Shape):
    __slots__ = ("_radius",)

    def __init__(self, shape_id: int, x: float, y: float, radius: float) -> None:
        super().__init__(shape_id, x, y)
        self._radius = radius

    @property
    def radius(self) -> float:
        return self._radius

    def aabb(self) -> AABB:
        r = self._radius
        return AABB(self._x - r, self._y - r, self._x + r, self._y + r)

    def intersects(self, other: Shape) -> bool:
        return other.intersects_circle(self)

    def intersects_circle(self, other: Circle) -> bool:
        dx = self._x - other._x
        dy = self._y - other._y
        reach = self._radius + other._radius
        return dx * dx + dy * dy <= reach * reach

    def intersects_rectangle(self, other: Rectangle) -> bool:
        # En yakın nokta hesabı Rectangle'da; C++ ile aynı devretme.
        return other.intersects_circle(self)

    def __repr__(self) -> str:
        return f"Circle(id={self._id}, x={self._x}, y={self._y}, r={self._radius})"
