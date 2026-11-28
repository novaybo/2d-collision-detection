"""Python motoru birim + parite testleri (C++: cpp/tests/test_collision.cpp).

    python3 -m unittest discover -s python/tests -v
"""

from __future__ import annotations

import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

from collision import (  # noqa: E402
    AABB,
    Circle,
    CollisionEngine,
    Rectangle,
    Shape,
    SpatialHash,
    load_world,
    save_world,
)


class GeometryTests(unittest.TestCase):
    def test_shape_is_abstract(self):
        with self.assertRaises(TypeError):
            Shape(0, 0.0, 0.0)  # type: ignore[abstract]

    def test_circle_circle(self):
        a = Circle(0, 0, 0, 1)
        self.assertTrue(a.intersects(Circle(1, 1.5, 0, 1)))   # iç içe
        self.assertTrue(a.intersects(Circle(1, 2.0, 0, 1)))   # temas
        self.assertFalse(a.intersects(Circle(1, 2.01, 0, 1)))  # ıskalama

    def test_rect_rect(self):
        a = Rectangle(0, 0, 0, 2, 2)
        self.assertTrue(a.intersects(Rectangle(1, 1, 1, 2, 2)))
        self.assertTrue(a.intersects(Rectangle(1, 2, 0, 2, 2)))   # kenar teması
        self.assertTrue(a.intersects(Rectangle(1, 2, 2, 2, 2)))   # köşe teması
        self.assertFalse(a.intersects(Rectangle(1, 2.01, 0, 2, 2)))

    def test_circle_rect_both_directions(self):
        rect = Rectangle(0, 0, 0, 2, 2)
        cases = [
            (Circle(1, 0, 0, 0.1), True),       # içeride
            (Circle(1, 2, 0, 1), True),         # kenar teması
            (Circle(1, 1.8, 1.8, 1), False),    # köşenin dışında (d≈1.13)
            (Circle(1, 1.5, 1.5, 0.75), True),  # köşeye değiyor (d≈0.707)
        ]
        for circle, expected in cases:
            self.assertEqual(rect.intersects(circle), expected, circle)
            self.assertEqual(circle.intersects(rect), expected, circle)

    def test_aabb(self):
        self.assertTrue(AABB(0, 0, 1, 1).overlaps(AABB(1, 1, 2, 2)))
        box = Rectangle(0, 5, 5, 4, 2).aabb()
        self.assertEqual((box.min_x, box.min_y, box.max_x, box.max_y), (3, 4, 7, 6))


class SpatialHashTests(unittest.TestCase):
    def test_cell_placement(self):
        grid = SpatialHash(10.0)
        grid.insert(AABB(5, 5, 15, 8), 7)  # iki hücre: (0,0) ve (1,0)
        self.assertEqual(grid.cell_count, 2)
        self.assertEqual(grid.entry_count, 2)
        self.assertEqual(grid.bucket(SpatialHash.key_for(1, 0)), [7])

    def test_negative_coordinates_match_cpp_key(self):
        grid = SpatialHash(10.0)
        self.assertEqual(grid.cell_x(-0.5), -1)
        # C++: (uint64(uint32(-1)) << 32) | uint32(-2)
        self.assertEqual(SpatialHash.key_for(-1, -2), 0xFFFFFFFF_FFFFFFFE)
        self.assertNotEqual(SpatialHash.key_for(-1, 0), SpatialHash.key_for(0, -1))

    def test_invalid_cell_size(self):
        with self.assertRaises(ValueError):
            SpatialHash(0.0)


def random_scene(n: int, size: float, seed: int):
    rng = random.Random(seed)
    shapes = []
    for i in range(n):
        x, y = rng.uniform(-size / 2, size), rng.uniform(-size / 2, size)
        if rng.random() < 0.5:
            shapes.append(Circle(i, x, y, rng.uniform(0.5, 4)))
        else:
            shapes.append(Rectangle(i, x, y, rng.uniform(0.5, 6), rng.uniform(0.5, 6)))
    return shapes


class ParityTests(unittest.TestCase):
    def check(self, n, size, seed, cell):
        engine = CollisionEngine(cell)
        engine.add_shapes(random_scene(n, size, seed))
        brute = sorted(engine.detect_brute_force())
        hashed = sorted(engine.detect_broad_phase())
        self.assertEqual(brute, hashed)
        self.assertGreater(len(brute), 0)
        # İkinci tur aynı sonucu vermeli (stamp/hash yeniden kurulumu).
        self.assertEqual(sorted(engine.detect_broad_phase()), hashed)

    def test_parity_sparse(self):
        for seed in (1, 2, 3):
            self.check(600, 300, seed, 16)

    def test_parity_dense_small_cells(self):
        self.check(500, 60, 42, 2)

    def test_cdw1_roundtrip(self):
        shapes = random_scene(50, 100, 9)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.bin"
            save_world(path, shapes)
            loaded = load_world(path)
        self.assertEqual([repr(s) for s in loaded], [repr(s) for s in shapes])

    def test_cpp_exported_scene(self):
        """C++'ın dışa aktardığı sahne okunabilmeli; brute == hash."""
        path = ROOT / "data" / "world_2000.bin"
        if not path.exists():
            self.skipTest("data/world_2000.bin yok")
        engine = CollisionEngine(16.0)
        engine.add_shapes(load_world(path))
        self.assertEqual(len(engine), 2000)
        self.assertEqual(sorted(engine.detect_brute_force()), sorted(engine.detect_broad_phase()))


if __name__ == "__main__":
    unittest.main()
