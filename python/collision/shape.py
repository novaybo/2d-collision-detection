"""Soyut şekil sınıfı (C++: include/collision/shape.hpp)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collision.aabb import AABB
    from collision.circle import Circle
    from collision.rectangle import Rectangle


class Shape(ABC):
    """Ortak kimlik/konum ve çarpışma arayüzü.

    C++'taki saf sanal fonksiyonların karşılığı ``@abstractmethod``'dur:
    ``Shape`` doğrudan örneklenemez. Double dispatch, C++ ile aynı şekilde
    ``intersects`` → ``intersects_circle`` / ``intersects_rectangle``
    çağrılarıyla yapılır.
    """

    # __slots__ her nesnedeki __dict__'i kaldırır; 1M nesnede bellek farkı
    # büyüktür. Rapor: "Python bellek yönetimi" bölümü.
    __slots__ = ("_id", "_x", "_y")

    def __init__(self, shape_id: int, x: float, y: float) -> None:
        self._id = shape_id
        self._x = x
        self._y = y

    @property
    def id(self) -> int:
        return self._id

    @property
    def x(self) -> float:
        return self._x

    @property
    def y(self) -> float:
        return self._y

    def set_position(self, x: float, y: float) -> None:
        self._x = x
        self._y = y

    @abstractmethod
    def aabb(self) -> AABB: ...

    @abstractmethod
    def intersects(self, other: Shape) -> bool: ...

    @abstractmethod
    def intersects_circle(self, other: Circle) -> bool: ...

    @abstractmethod
    def intersects_rectangle(self, other: Rectangle) -> bool: ...
