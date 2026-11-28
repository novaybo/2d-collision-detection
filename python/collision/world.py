"""CDW1 sahne dosyası okuma/yazma (C++: src/world.cpp → exportWorld).

C++ ``std::mt19937_64`` + ``uniform_real_distribution`` çıktısı Python'da
birebir üretilemez (dağılım implementasyona bağlı). Bu yüzden iki dil aynı
sahneyi C++'ın dışa aktardığı ikili dosyadan okur:

    char magic[4] = "CDW1"; uint32 count;
    her şekil: uint8 type (0=daire, 1=dikdörtgen), uint8 pad[3],
               double a, b, c, d   (küçük-endian)
    daire: x, y, radius, 0      dikdörtgen: x, y, width, height
"""

from __future__ import annotations

import math
import struct
from pathlib import Path

from collision.circle import Circle
from collision.rectangle import Rectangle
from collision.shape import Shape

MAGIC = b"CDW1"
_HEADER = struct.Struct("<4sI")
_RECORD = struct.Struct("<B3x4d")


def auto_world_size(count: int) -> float:
    return 10.0 * math.sqrt(count if count > 0 else 1)


def load_world(path: str | Path) -> list[Shape]:
    data = Path(path).read_bytes()
    if len(data) < _HEADER.size:
        raise ValueError(f"{path}: file too short")
    magic, count = _HEADER.unpack_from(data, 0)
    if magic != MAGIC:
        raise ValueError(f"{path}: bad magic {magic!r}")
    expected = _HEADER.size + count * _RECORD.size
    if len(data) != expected:
        raise ValueError(f"{path}: expected {expected} bytes, got {len(data)}")

    shapes: list[Shape] = []
    append = shapes.append
    for i, (kind, a, b, c, d) in enumerate(_RECORD.iter_unpack(memoryview(data)[_HEADER.size:])):
        if kind == 0:
            append(Circle(i, a, b, c))
        elif kind == 1:
            append(Rectangle(i, a, b, c, d))
        else:
            raise ValueError(f"{path}: unknown shape type {kind} at record {i}")
    return shapes


def save_world(path: str | Path, shapes: list[Shape]) -> None:
    out = bytearray(_HEADER.pack(MAGIC, len(shapes)))
    for shape in shapes:
        if isinstance(shape, Circle):
            out += _RECORD.pack(0, shape.x, shape.y, shape.radius, 0.0)
        elif isinstance(shape, Rectangle):
            out += _RECORD.pack(1, shape.x, shape.y, shape.width, shape.height)
        else:
            raise TypeError(f"unsupported shape: {type(shape).__name__}")
    Path(path).write_bytes(bytes(out))
