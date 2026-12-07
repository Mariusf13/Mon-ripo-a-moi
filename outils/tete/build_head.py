"""Nouvelle tête pour la figure planche : proportions réalistes, symétrique, coupe simple.

Repère local de la tête (mm) : x = largeur (symétrie x -> -x), y = vers le sommet du crâne, z = vers le visage.
La surface est une sphère géodésique (icosphère, symétrique par construction) projetée sur une
forme implicite (crâne, visage, mâchoire, nez, arcades, pommettes, oreilles, cheveux).
"""
import numpy as np
import trimesh

np.seterr(all='ignore')


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ell(p, c, r):
    q = (p - c) / r
    return (np.linalg.norm(q, axis=-1) - 1) * np.min(r)


def sph(p, c, r):
    return np.linalg.norm(p - c, axis=-1) - r


def capsule(p, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[..., None] * ab), axis=-1) - (ra + (rb - ra) * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def mirror_x(f):
    """fonction appliquée des deux côtés (|x|) : symétrie stricte"""
    def g(p):
        q = p.copy()
        q[..., 0] = np.abs(q[..., 0])
        return f(q)
    return g


P = dict(hair_top=1.5, hair_side=0.5, fringe=0.45)


def skull(p):
    return ell(p, np.array([0, 3.0, -0.9]), np.array([6.6, 7.8, 8.5]))


def face_sdf(p):
    d = skull(p)
    # front et visage (maxillaire)
    d = smin(d, ell(p, np.array([0, -2.6, 2.7]), np.array([5.4, 6.8, 5.5])), 1.8)
    # joues pleines
    d = smin(d, mirror_x(lambda q: ell(q, np.array([3.5, -3.4, 4.7]), np.array([2.0, 2.4, 2.1])))(p), 1.2)
    # mâchoire et menton
    d = smin(d, ell(p, np.array([0, -6.7, 3.1]), np.array([4.8, 2.9, 4.5])), 1.5)
    d = smin(d, ell(p, np.array([0, -8.6, 6.0]), np.array([2.2, 1.5, 1.6])), 1.0)
    # angles de la mâchoire
    d = smin(d, mirror_x(lambda q: sph(q, np.array([4.4, -6.2, 0.6]), 1.5))(p), 1.2)
    # pommettes (discrètes)
    d = smin(d, mirror_x(lambda q: ell(q, np.array([4.1, -1.0, 5.0]), np.array([1.5, 1.1, 1.4])))(p), 1.0)
    # arcades sourcilières
    d = smin(d, capsule(p, [-3.4, 1.6, 7.0], [3.4, 1.6, 7.0], 0.85, 0.85), 0.9)
    # orbites peu profondes + paupières
    d = smax(d, -mirror_x(lambda q: sph(q, np.array([2.4, 0.4, 8.6]), 1.25))(p), 0.8)
    d = smin(d, mirror_x(lambda q: ell(q, np.array([2.4, 0.45, 7.25]), np.array([1.1, 0.75, 0.6])))(p), 0.4)
    # nez : arête, pointe, ailes
    d = smin(d, capsule(p, [0, 0.6, 7.6], [0, -3.3, 9.1], 0.6, 0.95), 0.5)
    d = smin(d, mirror_x(lambda q: sph(q, np.array([0.95, -3.6, 8.0]), 0.75))(p), 0.45)
    # bouche (lèvres à peine marquées)
    d = smin(d, ell(p, np.array([0, -5.8, 7.0]), np.array([2.0, 0.9, 0.85])), 0.6)
    # oreilles
    d = smin(d, mirror_x(lambda q: ell(q, np.array([6.45, -0.6, -0.9]), np.array([0.9, 2.5, 1.5])))(p), 0.5)
    return d


def hair_mask(p):
    """1 là où il y a des cheveux. Ligne d'implantation fonction de la profondeur z."""
    y, z, ax = p[..., 1], p[..., 2], np.abs(p[..., 0])
    H = np.interp(z, [-9, -6, -3.2, -0.6, 1.4, 2.8, 4.8, 6.5, 9],
                     [-5.2, -4.6, -1.4, 2.3, 1.7, 3.8, 4.4, 5.5, 5.5])
    m = ss(H - 0.12, H + 0.12, y)
    # pas de cheveux sur les oreilles
    ear = np.exp(-(((y + 0.6) / 2.7) ** 2 + ((z + 0.9) / 1.8) ** 2)) * ss(5.0, 6.0, ax)
    return np.clip(m - 1.5 * ear, 0, 1)


def hair_thickness(p):
    y, z = p[..., 1], p[..., 2]
    t = P['hair_side'] + (P['hair_top'] - P['hair_side']) * ss(4.0, 9.0, y)
    # le dessus s'affine en arrivant sur le front (pas de visière)
    t *= 1 - 0.45 * ss(4.0, 7.5, z) * (1 - ss(7.0, 10.0, y))
    # mèches du dessus ramenées vers l'avant
    t += P['fringe'] * ss(6.5, 9.0, y) * ss(2.0, 6.0, z)
    return t


def head_sdf(p):
    d = face_sdf(p)
    hair = skull(p) - hair_thickness(p)
    m = hair_mask(p)
    hair = np.where(m > 0, hair + (1 - m) * 3.0, 1e3)
    return smin(d, hair, 0.1)


def build(subdiv=3, warp=0.35, center=(0, 0.3, 0.8)):
    ico = trimesh.creation.icosphere(subdivisions=subdiv)
    d = ico.vertices.copy()
    d[:, 2] += warp                      # plus de faces vers le visage
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    c = np.array(center)
    # du plus loin vers le centre : premier point dans la forme, puis dichotomie
    ts = np.linspace(16, 0.3, 320)
    pts = c + d[:, None, :] * ts[None, :, None]
    inside = head_sdf(pts) < 0
    first = inside.argmax(1)
    hi = ts[np.maximum(first - 1, 0)]
    lo = ts[first]
    for _ in range(30):
        mid = (hi + lo) / 2
        s = head_sdf(c + d * mid[:, None]) < 0
        lo = np.where(s, mid, lo)
        hi = np.where(s, hi, mid)
    V = c + d * ((hi + lo) / 2)[:, None]
    return trimesh.Trimesh(V, ico.faces, process=False)


if __name__ == '__main__':
    import sys
    h = build()
    # contrôle de symétrie : chaque sommet a son miroir
    from scipy.spatial import cKDTree
    mir = h.vertices * [-1, 1, 1]
    dist, _ = cKDTree(h.vertices).query(mir)
    print('faces', len(h.faces), 'étanche', h.is_watertight, 'écart de symétrie max %.2e mm' % dist.max())
    print('bornes', h.bounds.round(2).tolist())
    h.export(sys.argv[1] if len(sys.argv) > 1 else 'head_local.stl')
