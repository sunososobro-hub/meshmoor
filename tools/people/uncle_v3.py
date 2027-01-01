"""The uncle of uncle_v2.py with a new head (head.py): shape, skin, hair, moustache and chin, alive and dead. A new file, uncle_v2 stays as it is.

    MH_DATA=<makehuman/data> PEOPLE_CACHE=/tmp/cloth python3 tools/people/uncle_v3.py <out folder>"""
import sys, head, uncle_v2, upgrade
LINE = [.066, .072, .084, .066, .038, .012, -.012, -.018, -.022, -.050, -.058]        # see head.ANG: the corners have gone up
HEAD = dict(age=.80, line=LINE,
    shape={'head/head-round': .35, 'head/head-square': .12, 'head/head-fat-incr': .2, 'head/head-age-incr': .4, 'cheek/*-cheek-bones-incr': .6, 'cheek/*-cheek-inner-decr': .45, 'nose/nose-scale-horiz-incr': .5, 'nose/nose-hump-incr': .25, 'nose/nose-flaring-incr': .3,
           'eyes/*-eye-bag-incr': .8, 'eyes/*-eye-eyefold-down': .45, 'mouth/mouth-angles-down': .22, 'mouth/mouth-upperlip-volume-decr': .3, 'mouth/mouth-laugh-lines-in': .5, 'neck/neck-double-incr': .6, 'chin/chin-width-incr': .1},
    skin=dict(line=LINE, age=.75, tan=.55, red=.75, stubble=.8, brow=1.25, grey=.40, weather=.5, spots=.6), sheet=dict(grey=.32),
    hair=dict(back=dict(grey=.34), short_beard=dict(grey=.45), brows=dict(grey=.3)))
def describe(): o = uncle_v2.describe('uncle_v2'); o.update(name='uncle_v3', head=HEAD, iris=(84, 54, 34)); return o

if __name__ == '__main__': upgrade.build(describe(), sys.argv[1], skin=head.dead)
