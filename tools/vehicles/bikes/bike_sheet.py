"""One sheet of 16 small surfaces for the motorcycle (colour, normal, ORM). Hues live in the vertex colours, so the colours here are near white.
No text, no marks, no light direction."""
import functools, math, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N, PAD = 256, 8
TILES = ['plastic', 'cast', 'metal', 'seat', 'tread', 'sidewall', 'disc', 'fins', 'chain', 'pipe', 'grip', 'gloss', 'mesh', 'anodised', 'dark', 'rim']
#       how many metres one tile covers
SPAN = {'plastic': .22, 'cast': .20, 'metal': .22, 'seat': .30, 'fins': .09, 'pipe': .5, 'grip': .05, 'gloss': .5, 'mesh': .07, 'anodised': .2, 'dark': .22, 'rim': .3, 'disc': .3, 'chain': .1, 'tread': .2, 'sidewall': .2}

@functools.lru_cache
def full():
    rng = np.random.default_rng(540)
    def noise(s, n=N):
        a = gaussian_filter(rng.standard_normal((n, n)), s, mode='wrap'); return a / a.std()
    C, H, R, M = np.ones((4 * N, 4 * N, 3)), np.zeros((4 * N, 4 * N)), np.full((4 * N, 4 * N), .5), np.zeros((4 * N, 4 * N)); AO = np.ones((4 * N, 4 * N))
    v, u = np.mgrid[0:N, 0:N] / N
    for i, t in enumerate(TILES):
        fine, mid, big = noise(.8), noise(4), noise(22); c = np.ones((N, N)) * .95; h = np.zeros((N, N)); r = np.full((N, N), .5); m = np.zeros((N, N)); ao = np.ones((N, N)); tint = None
        if t in ('plastic', 'dark'):   # moulded grain
            h = .10 * noise(1.1); c = .93 + .02 * big; r = (.62 if t == 'plastic' else .45) + .03 * big
        elif t == 'cast':       # sand cast aluminium
            h = .11 * noise(.9) + .05 * mid; c = .92 + .025 * big + .01 * fine; r = .46 + .04 * big; m = np.full((N, N), .85)
        elif t == 'metal':      # machined, faint lines one way
            b = noise((.5, 12)); h = .12 * b; c = .93 + .02 * b + .015 * big; r = .30 + .03 * b + .02 * big; m = np.full((N, N), .92)
        elif t == 'anodised':
            h = .1 * noise(1); c = .95 + .01 * big; r = .36 + .02 * big; m = np.full((N, N), .8)
        elif t == 'seat':       # vinyl leather, fine cracks
            a, b = noise(2.2), noise(2.2); h = -.45 * np.exp(-(np.minimum(abs(a), abs(b)) / .16) ** 2); c = .92 + .03 * big + .05 * h; r = .58 + .03 * mid
        elif t in ('tread', 'sidewall'):
            c = .92 + .03 * big + .02 * fine; r = .82 + .03 * mid; h = .10 * noise(1)
            if t == 'tread':    # v: across the tyre 0..1; slanted rain grooves, mirrored about the middle, slick in the centre
                x = abs(v - .5) * 2; g = np.zeros((N, N))
                for off, a0, a1, w, k in ((.10, .06, .66, .050, .46), (.43, .34, .90, .044, .40), (.76, .12, .48, .042, .46)):
                    d = (u - off - k * (x - a0) * np.where(v > .5, 1, 1) - np.where(v > .5, 0, .5) + .5) % 1 - .5
                    g = np.maximum(g, np.clip(1.5 - abs(d) / (w * .5), 0, 1) * np.clip((x - a0) / .04, 0, 1) * np.clip((a1 - x) / .05, 0, 1))
                h = h - 7 * g; c = c * (1 - .72 * g); ao = 1 - .7 * g; r = r - .10 * np.clip(1 - x * 2.2, 0, 1)
            else:               # rings on the side
                for a in (.12, .2, .78, .86): h += 2.2 * np.exp(-((v - a) / .012) ** 2)
        elif t == 'disc':       # u round, v from the inner to the outer edge: drilled, fine turning marks
            b = noise((.5, 14)).T * 0 + noise((.6, 20)); h = .15 * b; c = .9 + .025 * b; r = .24 + .03 * b; m = np.full((N, N), .95); g = np.zeros((N, N))
            for cu, cv in ((.06, .24), (.20, .5), (.34, .76), (.56, .32), (.70, .58), (.84, .84)): g = np.maximum(g, np.clip((.052 - np.hypot((u - cu) * 1.05, (v - cv) * .62)) / .008 + .5, 0, 1))
            h -= 8 * gaussian_filter(g, 1); c = c * (1 - .93 * g); m = m * (1 - g); r = r + .5 * g; ao = 1 - .8 * g
        elif t == 'fins':       # radiator core: tubes across, fins zigzag between
            k = (v * 8) % 1; tube = k < .26; z = abs(((u * 40) % 1) - .5) * 2; h = np.where(tube, 2.5, z * 2 - 1); c = np.where(tube, .9, .35 + .4 * z); ao = np.where(tube, 1, .35 + .5 * z); r = r + .05; m = np.full((N, N), .6)
        elif t == 'chain':      # u along, one outer and one inner link; v across the height
            p = (u * 2) % 1; outer = u < .5; w = .30 + .12 * np.cos(2 * math.pi * p); body = abs(v - .5) < w; pin = np.hypot((np.minimum(p, 1 - p)) * .5, (v - .5)) < .13
            h = np.where(body, np.where(outer, 5., 2.5), 0); h = gaussian_filter(np.where(pin, h + 3, h), 1.2, mode='wrap'); c = np.where(body, .9, .18) * np.where(pin & body, 1.1, 1.); m = np.where(body, .85, .2); r = np.where(body, .42, .8); ao = np.where(body, 1, .4)
        elif t == 'pipe':       # stainless header, u along: straw then violet and blue near the head
            b = noise((.5, 12)); k = u[..., None]; stops = np.array([[.60, .56, .60], [.52, .50, .68], [.78, .62, .50], [.90, .80, .64], [.90, .87, .82], [.90, .89, .87]])
            tint = np.stack([np.interp(u, np.linspace(0, 1, 6), stops[:, q]) for q in range(3)], -1); tint = tint * (1 + .02 * b[..., None] + .03 * big[..., None]); r = .30 + .03 * b + .03 * big; m = np.full((N, N), .95); h = .1 * b
        elif t == 'grip':       # rubber ribs in diamonds
            d = np.maximum(abs(((u * 6 + v * 6) % 1) - .5), abs(((u * 6 - v * 6) % 1) - .5)) * 2; h = 6 * np.clip((.84 - d) * 6, 0, 1); ao = .5 + .5 * np.clip((.9 - d) * 6, 0, 1); c = .92 * (.75 + .25 * ao); r = np.full((N, N), .86)
        elif t == 'gloss':
            h = .05 * noise(3); c = .96 + .01 * big; r = .22 + .015 * big; m = np.full((N, N), .1)
        elif t == 'mesh':       # intake grille, hexagons
            q = np.full((N, N), 9.)
            for a in range(-1, 9):
                for b in range(-1, 9): q = np.minimum(q, np.hypot((u - (a + .5 * (b % 2)) / 6) * 6, (v - b / 8 - .06) * 6.9))
            w = np.clip((q - .40) / .05, 0, 1); h = 6 * gaussian_filter(w, 1, mode='wrap'); c = .06 + .9 * w; ao = .15 + .85 * w; r = r + .1
        elif t == 'rim':        # satin paint on a cast wheel
            h = .10 * noise(1.6); c = .95 + .012 * big; r = .34 + .02 * big; m = np.full((N, N), .55)
        y, x = i // 4 * N, i % 4 * N; s = np.s_[y:y + N, x:x + N]
        C[s] = np.clip(tint if tint is not None else np.repeat(np.asarray(c)[..., None], 3, 2), 0, 1); H[s] = h; R[s] = r; M[s] = m; AO[s] = ao
    nrm = np.zeros((4 * N, 4 * N, 3))
    for i in range(16):
        y, x = i // 4 * N, i % 4 * N; s = np.s_[y:y + N, x:x + N]; h = H[s]
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .16; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .16; n = np.stack([-gx, gy, np.ones_like(h)], -1); nrm[s] = n / np.linalg.norm(n, axis=-1, keepdims=True)
    im = lambda a: Image.fromarray(np.clip(np.rint(a * 255), 0, 255).astype('u1'))
    return im(C), im(nrm * .5 + .5), im(np.stack([AO, np.clip(R, .05, 1), np.clip(M, 0, 1)], -1))

def pictures(size):
    return [p if p.width == size else p.resize((size, size), Image.Resampling.LANCZOS) for p in full()]

def lay(tile, P, Nrm, U=None, span=None):
    """corner points (n, 3, 3) -> places on the sheet. Without given ones the tile lies flat on the side each face looks to and folds back at its edges"""
    i = TILES.index(tile)
    if U is None:
        ax = np.argmax(np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])), 1); k = np.array([[2, 1], [0, 2], [0, 1]])[ax]
        U = np.take_along_axis(P, k[:, None, :].repeat(3, 1), 2) / (span or SPAN[tile]); U = np.abs((U + 1) % 2 - 1)
    pad = PAD / N; return (np.clip(U, 0, 1) * (1 - 2 * pad) + pad + np.array([i % 4, i // 4])) / 4
