"""Eksen-hizalı sınır kutusu (C++: include/collision/aabb.hpp)."""


class AABB:
    """Kenarlar dahil: yalnızca kenar/köşe teması da örtüşme sayılır."""

    __slots__ = ("min_x", "min_y", "max_x", "max_y")

    def __init__(self, min_x: float, min_y: float, max_x: float, max_y: float) -> None:
        self.min_x = min_x
        self.min_y = min_y
        self.max_x = max_x
        self.max_y = max_y

    @property
    def width(self) -> float:
        return self.max_x - self.min_x

    @property
    def height(self) -> float:
        return self.max_y - self.min_y

    def overlaps(self, other: "AABB") -> bool:
        return (
            self.min_x <= other.max_x
            and self.max_x >= other.min_x
            and self.min_y <= other.max_y
            and self.max_y >= other.min_y
        )

    def __repr__(self) -> str:
        return f"AABB({self.min_x}, {self.min_y}, {self.max_x}, {self.max_y})"
