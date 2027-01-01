"""A belt-fed general purpose machine gun in the MG3 pattern: styles/modern/realistic/weapons/belt_mg.glb
  python3 tools/weapons/guns/mg3.py && python3 tools/bake.py styles/modern/realistic/weapons/belt_mg.glb
Same frame as tools/weapons/guns/firearms.py (metres, +Z forward, Y up, +X left, origin in the fist). No marks, no maker's name.
The belt box and the belt hang on the left and lie wholly inside x .0128....11, y -.12....12, z .02....17, and nothing else does:
a game can cut them out by that box."""
import math
import bpy
from firearms import Gun, side, front, box, ring, pin, arc, octagon, loop


def belt_mg():
    g = Gun(); Y = .078
    # grip and butt
    g.add(side([(-.020, .042), (-.028, .016), (-.040, -.050), (-.006, -.060), (.006, -.022), (.012, -.008), (.010, .042)], .0130), 'polymer', .0045, 3)
    g.add(side([(-.095, .100), (-.180, .092), (-.300, .094), (-.312, .090), (-.312, -.020), (-.286, -.024), (-.215, .030), (-.095, .050)], .0170), 'polymer', .0070, 3)
    g.add(side([(-.312, .096), (-.326, .092), (-.326, -.022), (-.312, -.028)], .0180), 'rubber', .0030, 2)
    # stamped square receiver, trigger housing, feed cover with its latch
    g.add(box(-.0118, .0118, .050, .106, -.096, .215), 'frame', .0022, 2)
    g.add(box(-.0110, .0110, .038, .052, -.040, .090), 'frame', .0014, 1)
    g.add(side([(-.030, .106), (.170, .106), (.166, .122), (.120, .128), (.000, .128), (-.030, .116)], .0118), 'steel', .0022, 2)
    g.add(box(-.0070, .0070, .128, .132, .030, .120), 'frame', .0010, 1)
    g.add(pin(-.0122, .0122, .114, -.026, .0050), 'bright', .0006, 1)
    for z in (-.070, .060, .190): g.add(pin(-.0124, .0124, .064, z, .0034), 'steel', .0004, 1)
    # cocking handle and ejection chute
    g.add(pin(-.034, -.012, .082, .130, .0055), 'steel', .0008, 1)
    g.add(box(-.0085, .0085, .044, .050, .100, .160), 'hole', 0)
    # square barrel jacket with long vents, the barrel inside
    vents = [box(-.05, .05, Y - .009, Y + .009, .245 + i * .068, .300 + i * .068) for i in range(5)]
    g.add(front(octagon(.0215, .0230, .0060), .215, .590, y=Y), 'frame', .0012, 1, vents + [front(ring(.0165, 14), .20, .70, y=Y)])
    g.add(front(ring(.0100, 16), .215, .640, y=Y), 'steel', .0006, 1)
    g.add(front(ring(.0225, 16), .586, .606, y=Y), 'steel', .0014, 1, [front(ring(.0102, 12), .55, .70, y=Y)])
    # muzzle booster: a collar and a flared cone
    g.add(front(ring(.0150, 16), .628, .662, y=Y), 'steel', .0012, 1)
    g.add(front(ring(.0135, 16), .662, .712, y=Y, scale=1.55), 'steel', .0010, 1, [front(ring(.0070, 12), .69, .80, y=Y)])
    g.add(front(ring(.0068, 12), .690, .692, y=Y), 'hole', 0)
    # sights: a notched leaf on the receiver, a tall post on the jacket
    g.add(box(-.0100, .0100, .127, .134, -.006, .016), 'steel', .0008, 1)
    g.add(box(-.0080, .0080, .134, .1500, .000, .008), 'steel', .0006, 1, [box(-.0022, .0022, .1425, .17, -.02, .02)])
    g.add(side([(.552, Y + .018), (.586, Y + .018), (.576, .122), (.562, .122)], .0055), 'steel', .0010, 1)
    g.add(box(-.0012, .0012, .120, .1500, .5680, .5710), 'steel', 0)
    # bipod folded back under the jacket
    g.add(box(-.0200, .0200, .046, .060, .560, .584), 'steel', .0014, 1)
    for s in (-1, 1):
        g.add(front(ring(.0052, 8), .330, .574, x=s * .0150, y=.048), 'steel', .0006, 1)
        g.add(box(s * .0150 - .0065, s * .0150 + .0065, .034, .050, .322, .346), 'steel', .0014, 1)
    # guard and trigger
    n = 7; outer = [(.010, .020)] + arc(.034, .016, .0150, -110, -25, n) + [(.052, .028)]; inner = [(.012, .025)] + arc(.034, .0175, .0122, -110, -25, n) + [(.048, .028)]
    g.add(loop(outer, inner, .0050), 'frame', .0008, 1)
    g.add(side([(.020, .039), (.028, .039), (.0285, .032), (.0325, .020), (.029, .0185), (.0245, .028), (.020, .033)], .0032), 'steel', .0010)
    # belt box on the left, with its lid lip and ribs
    g.add(box(.0260, .1000, -.104, .000, .034, .150), 'olive', .0050, 2)
    g.add(box(.0250, .1010, .000, .008, .032, .152), 'olive', .0016, 1)
    for z in (.062, .092, .122): g.add(box(.1000, .1030, -.092, -.012, z - .004, z + .004), 'olive', .0010, 1)
    # the belt: rounds in links, up out of the box and into the feed tray
    path = [(.070, .004), (.066, .022), (.059, .040), (.050, .057), (.042, .073), (.034, .087), (.027, .098), (.020, .106)]
    for x, y in path:
        g.add(front(ring(.0058, 10), .062, .112, x=x, y=y), 'brass', .0006, 1)
        g.add(front(ring(.0058, 10), .112, .126, x=x, y=y, scale=.62), 'brass', .0004, 1)
        g.add(front(ring(.0040, 8), .124, .138, x=x, y=y, scale=.30), 'copper', .0003, 1)
        for z in (.076, .100): g.add(front(ring(.0068, 10), z, z + .007, x=x, y=y), 'steel', .0004, 1)
    g.save('belt_mg')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); belt_mg()
