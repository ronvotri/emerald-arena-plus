import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from make_bps_patch import apply, create  # noqa: E402


class BpsRoundTrip(unittest.TestCase):
    def check(self, source: bytes, target: bytes) -> bytes:
        patch = create(source, target)
        self.assertEqual(apply(source, patch), target)
        return patch

    def test_moved_inserted_and_padded_data(self):
        rng = random.Random(7)
        source = bytes(rng.randrange(256) for _ in range(20000))
        target = (source[:3000] + b"VIET" + source[9000:15000] + source[3000:9000]
                  + bytes(rng.randrange(256) for _ in range(500)) + b"\xff" * 4000 + source[15000:])
        self.assertLess(len(self.check(source, target)), 2000)  # moved blocks are copied, not stored

    def test_target_larger_than_source_and_identical(self):
        self.check(b"abc" * 100, b"abc" * 100 + b"\x00" * 1000)
        self.check(b"same" * 50, b"same" * 50)

    def test_wrong_source_is_rejected(self):
        patch = create(b"a" * 64 + b"b" * 64, b"c" * 128)
        with self.assertRaises(ValueError):
            apply(b"z" * 128, patch)


if __name__ == "__main__":
    unittest.main()
