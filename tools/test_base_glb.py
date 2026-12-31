import os, struct, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import glb

class Container(unittest.TestCase):
    def test_round_trip(self):
        for n in range(5):
            b = glb.pack({'n': '樹' * n}, b'x' * n); j, d = glb.unpack(b)
            self.assertEqual((j, d.rstrip(b'\0'), len(b) % 4, len(d) % 4), ({'n': '樹' * n}, b'x' * n, 0, 0))
            self.assertEqual(struct.unpack_from('<I', b, 8)[0], len(b))
    def test_refuses_damage(self):
        b = glb.pack({'a': 1}, b'1234'); grown = b[:12] + struct.pack('<I', 9999) + b[16:]
        for bad in (b'', b[:10], b[:-1], b + b'\0', b'nope' + b[4:], grown):
            with self.assertRaises(ValueError): glb.unpack(bad)

if __name__ == '__main__': unittest.main()
