"""Points and faces with numpy: curves through old vertices, sheets of triangles. Nothing here knows about files, bones or materials."""
import numpy as np

def ring(P, c, ax, gap=.75):
    """loose points of one edge -> ordered round c, seen in the plane of the two axes `ax`; returns (points, closed). A hole wider than `gap` radians leaves the curve open there"""
    Q = np.unique(P.round(4), axis=0); a = np.arctan2((Q - c) @ ax[0], (Q - c) @ ax[1]); o = np.argsort(a); Q, a = Q[o], a[o]; g = np.diff(np.r_[a, a[0] + 2 * np.pi]); k = int(np.argmax(g))
    if g[k] > gap: return np.roll(Q, -k - 1, 0), False
    return np.concatenate([Q, Q[:1]]), True
def even(Q, m=161):
    """m points at equal distances along the curve, and its length"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, s[-1], m); return np.stack([np.interp(t, s, Q[:, k]) for k in range(3)], 1), s[-1]
def relax(Q, shut, times=6):
    """take the kinks out of a curve; open ends stay where they are, a closed one keeps last = first"""
    for _ in range(times): R = Q.copy(); R[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4; R[0] = R[-1] = (Q[1] + 2 * Q[0] + Q[-2]) / 4 if shut else Q[0]; R[-1] = R[0] if shut else Q[-1]; Q = R
    return Q
def sheet(P, out):
    """rows x cols x 3 points -> (points, normals, faces) with smooth normals, also over the seam when first and last column meet; out: a point inside, or a function giving the outside direction"""
    r, c = P.shape[:2]; i = np.arange(r * c).reshape(r, c); a, b, e, f = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); F = np.concatenate([np.stack([a, e, f], 1), np.stack([a, f, b], 1)])
    du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); shut = np.linalg.norm(P[:, 0] - P[:, -1], axis=1).max() < 1e-6
    if shut: du[:, 0] = du[:, -1] = (P[:, 1] - P[:, -2]) / 2
    N = np.cross(dv, du).reshape(-1, 3); V = P.reshape(-1, 3); o = out(V) if callable(out) else V - out; N *= np.sign((N * o).sum(1, keepdims=True)) + 1e-9; return V, N, F
def facing(V, N, F):
    """unit normals, and the faces turned to the side the normals point to; faces without area are dropped"""
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); f = (g * N[F].sum(1)).sum(1) < 0; F[f] = F[f][:, ::-1]; return N, F[np.linalg.norm(g, axis=1) > 1e-10]
