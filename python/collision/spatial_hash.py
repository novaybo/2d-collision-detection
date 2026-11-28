"""Tekdüze ızgara geniş fazı (C++: src/spatial_hash.cpp)."""

from __future__ import annotations

import math

from collision.aabb import AABB

_MASK32 = 0xFFFFFFFF


class SpatialHash:
    """Her nesne, AABB'sinin dokunduğu her hücreye kaydedilir.

    AABB'leri örtüşen iki nesne en az bir ortak hücreyi paylaşır; bu yüzden
    komşu sorgusu eksiksizdir (yanlış negatif yok).
    """

    __slots__ = ("_cell_size", "_inv_cell_size", "_cells", "_entries")

    def __init__(self, cell_size: float) -> None:
        if not cell_size > 0.0:
            raise ValueError("SpatialHash: cell_size must be positive")
        self._cell_size = cell_size
        self._inv_cell_size = 1.0 / cell_size
        self._cells: dict[int, list[int]] = {}
        self._entries = 0

    def clear(self) -> None:
        self._cells = {}
        self._entries = 0

    def insert(self, box: AABB, shape_id: int) -> None:
        x0 = self.cell_x(box.min_x)
        x1 = self.cell_x(box.max_x)
        y0 = self.cell_y(box.min_y)
        y1 = self.cell_y(box.max_y)
        cells = self._cells
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                key = self.key_for(cx, cy)
                bucket = cells.get(key)
                if bucket is None:
                    cells[key] = [shape_id]
                else:
                    bucket.append(shape_id)
                self._entries += 1

    def cell_x(self, x: float) -> int:
        return math.floor(x * self._inv_cell_size)

    def cell_y(self, y: float) -> int:
        return math.floor(y * self._inv_cell_size)

    @staticmethod
    def key_for(cx: int, cy: int) -> int:
        # C++'taki uint32 dönüşümü + 64 bit paketleme ile aynı anahtar.
        return ((cx & _MASK32) << 32) | (cy & _MASK32)

    def bucket(self, key: int) -> list[int] | None:
        return self._cells.get(key)

    @property
    def cell_size(self) -> float:
        return self._cell_size

    @property
    def cell_count(self) -> int:
        return len(self._cells)

    @property
    def entry_count(self) -> int:
        return self._entries
