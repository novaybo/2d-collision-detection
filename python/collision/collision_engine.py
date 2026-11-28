"""Çarpışma motoru (C++: include/collision/collision_engine.hpp).

Şekillerin sahibi; O(N²) referans algoritmayı veya spatial hash geniş fazı +
dar faz testlerini çalıştırır. ``SpatialHash`` ile composition ilişkisi vardır.
"""

from __future__ import annotations

from typing import Callable, Iterable

from collision.shape import Shape
from collision.spatial_hash import SpatialHash

OnPair = Callable[[int, int], None]


def _ignore(_a: int, _b: int) -> None:
    pass


class CollisionEngine:
    __slots__ = ("_shapes", "_hash", "_stamps", "_stamp_counter", "_last_candidate_tests")

    def __init__(self, cell_size: float = 16.0) -> None:
        self._shapes: list[Shape] = []
        self._hash = SpatialHash(cell_size)
        self._stamps: list[int] = []
        self._stamp_counter = 0
        self._last_candidate_tests = 0

    # --- sahiplik -----------------------------------------------------
    def add_shape(self, shape: Shape) -> None:
        self._shapes.append(shape)

    def add_shapes(self, shapes: Iterable[Shape]) -> None:
        self._shapes.extend(shapes)

    def __len__(self) -> int:
        return len(self._shapes)

    def shape_at(self, i: int) -> Shape:
        return self._shapes[i]

    @property
    def cell_size(self) -> float:
        return self._hash.cell_size

    @property
    def hash_cell_count(self) -> int:
        return self._hash.cell_count

    @property
    def hash_entry_count(self) -> int:
        return self._hash.entry_count

    @property
    def last_candidate_tests(self) -> int:
        """Son geniş faz turunda yapılan dar faz testi sayısı."""
        return self._last_candidate_tests

    # --- algoritmalar -------------------------------------------------
    def for_each_brute_force(self, on_pair: OnPair = _ignore) -> int:
        """Referans algoritma: her sırasız çift tam bir kez test edilir."""
        shapes = self._shapes
        n = len(shapes)
        count = 0
        for i in range(n):
            a = shapes[i]
            for j in range(i + 1, n):
                if a.intersects(shapes[j]):
                    on_pair(i, j)
                    count += 1
        return count

    def for_each_broad_phase(self, on_pair: OnPair = _ignore) -> int:
        """Spatial hash'i yeniden kur, yalnızca adayları test et."""
        shapes = self._shapes
        n = len(shapes)
        grid = self._hash

        grid.clear()
        for i in range(n):
            grid.insert(shapes[i].aabb(), i)

        if len(self._stamps) < n:
            self._stamps = [0] * n
        stamps = self._stamps

        count = 0
        candidates = 0
        for i in range(n):
            self._stamp_counter += 1
            stamp = self._stamp_counter

            a = shapes[i]
            box = a.aabb()
            x0 = grid.cell_x(box.min_x)
            x1 = grid.cell_x(box.max_x)
            y0 = grid.cell_y(box.min_y)
            y1 = grid.cell_y(box.max_y)

            for cx in range(x0, x1 + 1):
                for cy in range(y0, y1 + 1):
                    bucket = grid.bucket(SpatialHash.key_for(cx, cy))
                    if bucket is None:
                        continue
                    for j in bucket:
                        # Her sırasız çift, küçük indeks işlenirken bir kez.
                        if j <= i:
                            continue
                        if stamps[j] == stamp:
                            continue
                        stamps[j] = stamp
                        candidates += 1
                        if a.intersects(shapes[j]):
                            on_pair(i, j)
                            count += 1

        self._last_candidate_tests = candidates
        return count

    def detect_brute_force(self) -> list[tuple[int, int]]:
        pairs: list[tuple[int, int]] = []
        self.for_each_brute_force(lambda a, b: pairs.append((a, b)))
        return pairs

    def detect_broad_phase(self) -> list[tuple[int, int]]:
        pairs: list[tuple[int, int]] = []
        self.for_each_broad_phase(lambda a, b: pairs.append((a, b)))
        return pairs
