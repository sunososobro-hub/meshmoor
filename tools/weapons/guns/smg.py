"""A short worn submachine gun of no particular make: styles/modern/realistic/weapons/compact_smg.glb
  python3 tools/weapons/guns/smg.py && python3 tools/bake.py styles/modern/realistic/weapons/compact_smg.glb
Same frame as tools/weapons/guns/firearms.py (metres, +Z forward, Y up, origin in the fist). No marks, no maker's name.
The straight magazine lies wholly inside x ±.0135, y -.14...012, z .06...12, and nothing else does: a game can cut it out by that box."""
import math, random
import bpy
from firearms import Gun, side, front, box, ring, pin, arc, octagon, loop
from firearms_worn import tube, around, lanyard


def smg():
    g = Gun(); Y = .078; rnd = random.Random(581)
    g.add(side([(-.018, .040), (-.024, .020), (-.028, -.005), (-.042, -.054), (-.008, -.060), (.004, -.024), (.012, -.014), (.008, -.004), (.012, .022), (.020, .040)], .0128), 'polymer', .0045, 3)
    for s in (-1, 1):
        for i in range(9): y = .012 - i * .0068; z = -.008 + .27 * y; g.add(side([(z - .012, y - .0011), (z + .009, y - .0011), (z + .009, y + .0011), (z - .012, y + .0011)], .0006, x=s * .0130), 'rubber', 0)
    # lower, magazine well, boxy upper with a rail
    g.add(side([(-.058, .036), (.058, .036), (.060, .0124), (.111, .0124), (.116, .036), (.134, .040), (.134, .062), (-.058, .062)], .0118), 'frame', .0016)
    g.add(front(octagon(.0160, .0200, .006), -.075, .165, y=.0805), 'frame', .0014, 2, [box(-.03, -.0105, .072, .090, .040, .098)])
    g.add(box(-.0120, .0, .0730, .0880, .041, .097), 'steel', .0006, 1)
    for i in range(20): z = -.066 + i * .0112; g.add(box(-.0100, .0100, .1006, .1042, z, z + .0058), 'frame', .0005, 1)
    # charging handle on the left
    g.add(pin(.0150, .0250, .090, .120, .0042), 'steel', .0008, 1)
    # short handguard with slots, taped and corded
    slots = [box(-.04, .04, Y - .0045, Y + .0045, .178 + i * .030, .198 + i * .030) for i in range(3)]
    g.add(front(octagon(.0195, .0215, .0080), .165, .272, y=Y - .001), 'polymer', .0014, 1, slots)
    g.add(front(ring(.0150, 14), .170, .270, y=Y), 'hole', 0)
    g.add(front(octagon(.0212, .0236, .0086), .250, .268, y=Y - .001), 'tape', .0015, 1)
    for i in range(4):
        z = .172 + i * .010; g.add(tube(around(Y - .001, .0210, .0233, z + rnd.uniform(-.001, .001), .008 * (-1) ** i, .008), .0019, 5), 'cord', 0)
    # upright grip under the handguard
    g.add(box(-.0115, .0115, .048, .060, .188, .236), 'frame', .0012)
    g.add(side([(.196, .050), (.228, .050), (.226, -.030), (.198, -.030)], .0140), 'polymer', .0085, 3)
    for i, (y, t) in enumerate(((.012, .0030), (-.006, -.0026))):
        g.add(side([(.195, y - .006 - t), (.229, y - .006 + t), (.229, y + .006 + t), (.195, y + .006 - t)], .0148), 'olive', .0050, 2)
    g.add(box(-.0145, .0145, -.036, -.030, .195, .229), 'polymer', .0028)
    # barrel and a fat muzzle nut
    g.add(front(ring(.0085, 16), .268, .340, y=Y), 'steel', .0006, 1)
    g.add(front(ring(.0125, 16), .322, .356, y=Y), 'steel', .0010, 1, [front(ring(.0056, 12), .34, .40, y=Y)])
    g.add(front(ring(.0054, 12), .339, .341, y=Y), 'hole', 0)
    # straight magazine, ribbed, with a foot
    g.add(side([(.068, .0119), (.103, .0119), (.112, -.124), (.077, -.124)], .0100), 'magazine', .0016)
    for s in (-1, 1):
        for dz in (.010, .024): g.add(side([(.068 + dz, .000), (.0715 + dz, .000), (.0785 + dz, -.110), (.075 + dz, -.110)], .0007, x=s * .0103), 'magazine', .0005, 1)
    g.add(side([(.0755, -.124), (.114, -.124), (.115, -.135), (.076, -.135)], .0122), 'polymer', .0015, 1)
    # front post in two ears
    g.add(side([(.284, Y + .004), (.316, Y + .004), (.308, .120), (.294, .120)], .0050), 'steel', .0010, 1)
    for s in (-1, 1): g.add(side([(.293, .118), (.309, .118), (.306, .143), (.297, .143)], .0012, x=s * .0066), 'steel', .0004, 1)
    g.add(box(-.0010, .0010, .118, .1405, .2990, .3015), 'steel', 0)
    # red dot
    g.add(box(-.0125, .0125, .104, .112, -.006, .052), 'frame', .0012); g.add(pin(.010, .017, .108, .010, .0042), 'steel', .0005, 1)
    g.add(box(-.0165, .0165, .111, .143, .022, .040), 'frame', .0030, 2, [box(-.0128, .0128, .1165, .1390, -.1, .1)])
    g.add(box(-.0127, .0127, .1166, .1170, .030, .0305), 'glass', 0); g.add(front(ring(.0009, 8), .0292, .0298, y=.1285), 'hole', 0)
    g.add(box(-.0140, .0140, .111, .1165, -.004, .024), 'frame', .0015)
    # end cap and a two-rod stock pulled out
    g.add(front(octagon(.0150, .0190, .006), -.088, -.074, y=.0805), 'steel', .0012, 1)
    for y in (.094, .062): g.add(front(ring(.0042, 10), -.240, -.080, x=0, y=y), 'steel', .0004, 1)
    g.add(side([(-.238, .104), (-.258, .102), (-.254, .006), (-.242, .006), (-.234, .052)], .0130), 'polymer', .0035, 2)
    g.add(side([(-.256, .100), (-.266, .098), (-.261, .010), (-.253, .010)], .0142), 'rubber', .0022, 2)
    g.add(front(ring(.0062, 10), -.196, -.168, y=.094), 'olive', .0010, 1)
    # guard, trigger, pins, catch, lanyard
    n = 7; outer = [(.012, .014)] + arc(.034, .012, .0140, -110, -25, n) + [(.0495, .022)]; inner = [(.013, .020)] + arc(.034, .0135, .0115, -110, -25, n) + [(.0460, .022)]
    g.add(loop(outer, inner, .0050), 'frame', .0008, 1); g.add(side([(.021, .040), (.028, .040), (.0285, .030), (.0325, .0165), (.029, .0150), (.0245, .026), (.021, .033)], .0032), 'steel', .0010)
    for z, y in ((.012, .049), (-.046, .052), (.128, .050)): g.add(pin(-.0128, .0128, y, z, .0034), 'steel', .0004, 1)
    g.add(pin(.0110, .0150, .052, -.012, .0052), 'steel', .0006, 1); g.add(side([(-.013, .0500), (.008, .0505), (.008, .0535), (-.013, .0540)], .0012, x=.0155), 'steel', .0005, 1)
    lanyard(g, .0150, .050, -.050)
    g.save('compact_smg')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); smg()
