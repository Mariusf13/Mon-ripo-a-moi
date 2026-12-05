"""Remodelage propre de la maquette pour l'impression 3D, sans Blender (numpy seul).

Même méthode que outils/remodelage_blender.py :
  1. voxelisation par nombre d'enroulement (robuste aux arêtes défectueuses)
  2. léger flou du volume
  3. maillage « surface nets » : quads, un seul volume fermé
  4. lissage de Taubin (lisse les facettes sans faire maigrir le modèle)
  5. contrôle manifold / volume et export STL binaire

Utilisation :
    python3 outils/remodelage_numpy.py ENTREE.stl SORTIE.stl [voxel_mm] [iterations_lissage]
"""
import sys, struct, numpy as np


def lire_stl(chemin):
    d = open(chemin, 'rb').read()
    n = int.from_bytes(d[80:84], 'little')
    a = np.frombuffer(d[84:84 + 50 * n], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    return a['v'].reshape(-1, 3, 3).astype(np.float64)


def ecrire_stl(chemin, tri):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-20
    rec = np.zeros(len(tri), dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    rec['n'] = n
    rec['v'] = tri.reshape(-1, 9)
    with open(chemin, 'wb') as f:
        f.write(b'planche v5 remodelee'.ljust(80, b' '))
        f.write(struct.pack('<I', len(tri)))
        f.write(rec.tobytes())


def voxeliser(tri, h, marge=4):
    lo = tri.reshape(-1, 3).min(0) - marge * h
    hi = tri.reshape(-1, 3).max(0) + marge * h
    shape = np.ceil((hi - lo) / h).astype(int) + 1
    delta = np.zeros(shape + [0, 0, 1], dtype=np.int16)
    for t in tri:
        n_z = np.cross(t[1] - t[0], t[2] - t[0])[2]
        if abs(n_z) < 1e-12:
            continue
        p = (t - lo) / h
        i0, j0 = np.ceil(p[:, :2].min(0)).astype(int)
        i1, j1 = np.floor(p[:, :2].max(0)).astype(int)
        if i1 < i0 or j1 < j0:
            continue
        I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij')
        x, y = I.ravel() + 0.0, J.ravel() + 0.0
        (x0, y0), (x1, y1), (x2, y2) = p[0, :2], p[1, :2], p[2, :2]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den
        b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den
        c = 1 - a - b
        e = -1e-9
        ok = (a >= e) & (b >= e) & (c >= e)
        if not ok.any():
            continue
        z = a[ok] * p[0, 2] + b[ok] * p[1, 2] + c[ok] * p[2, 2]
        k = np.clip(np.ceil(z).astype(int), 0, shape[2])
        # rayon montant : face orientée vers le bas = on entre (+1)
        np.add.at(delta, (I.ravel()[ok], J.ravel()[ok], k), 1 if n_z < 0 else -1)
    w = np.cumsum(delta, axis=2)[:, :, :shape[2]]
    return (w > 0), lo


def flou(vol, sigma):
    r = int(np.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    f = vol.astype(np.float32)
    for ax in range(3):
        g = np.zeros_like(f)
        for d, kd in zip(range(-r, r + 1), k):
            g += kd * np.roll(f, d, axis=ax)
        f = g
    return f


def lever_ambiguites(f, iso=0.5):
    """Supprime les contacts en damier (par arête ou par coin) qui rendent le maillage non manifold."""
    s = f > iso
    for _ in range(20):
        avant = s.copy()
        for a, b in [(0, 1), (0, 2), (1, 2)]:
            def v(da, db):
                sl = [slice(None)] * 3
                sl[a] = slice(da, s.shape[a] - 1 + da)
                sl[b] = slice(db, s.shape[b] - 1 + db)
                return tuple(sl)
            p00, p11, p01, p10 = s[v(0, 0)], s[v(1, 1)], s[v(0, 1)], s[v(1, 0)]
            amb = (p00 == p11) & (p01 == p10) & (p00 != p01)
            for da in (0, 1):
                for db in (0, 1):
                    s[v(da, db)] |= amb
        n = s.shape
        coins = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        C = [s[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k] for i, j, k in coins]
        tot = sum(c.astype(np.int8) for c in C)
        amb = np.zeros_like(C[0])
        for c in range(4):
            o = 7 - c
            for tot_val, cible in ((2, True), (6, False)):
                amb |= (tot == tot_val) & (C[c] == cible) & (C[o] == cible)
        for i, j, k in coins:
            s[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k] |= amb
        if (s == avant).all():
            break
    f = f.copy()
    f[s & ~(f > iso)] = iso + 0.02
    return f


def surface_nets(f, iso=0.5):
    f = lever_ambiguites(f, iso)
    s = f > iso
    nx, ny, nz = f.shape
    # cellules traversées par la surface
    coins = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    S = np.stack([s[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k] for i, j, k in coins])
    actif = S.any(0) & ~S.all(0)
    idx = -np.ones(actif.shape, dtype=np.int64)
    cell = np.argwhere(actif)
    idx[tuple(cell.T)] = np.arange(len(cell))
    # position du sommet = moyenne des croisements sur les 12 arêtes de la cellule
    acc = np.zeros((len(cell), 3))
    cnt = np.zeros(len(cell))
    c0 = cell
    for a, b in [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]:
        pa, pb = np.array(coins[a]), np.array(coins[b])
        va = f[tuple((c0 + pa).T)]
        vb = f[tuple((c0 + pb).T)]
        m = (va > iso) != (vb > iso)
        t = (iso - va[m]) / (vb[m] - va[m])
        acc[m] += (c0[m] + pa) + t[:, None] * (pb - pa)
        cnt[m] += 1
    V = acc / cnt[:, None]
    # un quad par arête de grille traversée
    quads = []
    for ax in range(3):
        o = [d for d in range(3) if d != ax]
        sl0 = [slice(1, n - 1) for n in f.shape]
        sl1 = list(sl0)
        sl0[ax] = slice(0, f.shape[ax] - 1)
        sl1[ax] = slice(1, f.shape[ax])
        for d in o:
            sl0[d] = sl1[d] = slice(1, f.shape[d] - 1)
        a0, a1 = s[tuple(sl0)], s[tuple(sl1)]
        e = np.argwhere(a0 != a1)
        sens = a0[tuple(e.T)]
        e[:, o[0]] += 1
        e[:, o[1]] += 1
        def cellule(d0, d1):
            c = e.copy()
            c[:, o[0]] -= d0
            c[:, o[1]] -= d1
            return idx[tuple(c.T)]
        q = np.stack([cellule(1, 1), cellule(0, 1), cellule(0, 0), cellule(1, 0)], 1)
        if ax == 1:
            sens = ~sens
        q[sens] = q[sens][:, ::-1]
        quads.append(q)
    return V, np.concatenate(quads)


def taubin(V, Q, iterations, lam=0.5, mu=-0.53):
    E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    E = np.unique(np.sort(E, 1), axis=0)
    deg = np.bincount(E.ravel(), minlength=len(V)).astype(float)[:, None]
    for _ in range(iterations):
        for fac in (lam, mu):
            S = np.zeros_like(V)
            np.add.at(S, E[:, 0], V[E[:, 1]])
            np.add.at(S, E[:, 1], V[E[:, 0]])
            V = V + fac * (S / deg - V)
    return V


def controle(V, T):
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    _, c = np.unique(E, axis=0, return_counts=True)
    t = V[T]
    vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    return int((c != 2).sum()), vol


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    h = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
    it = int(sys.argv[4]) if len(sys.argv) > 4 else 300
    tri = lire_stl(src)
    occ, lo = voxeliser(tri, h)
    f = flou(occ, 0.7)
    Vg, Q = surface_nets(f)
    V = taubin(Vg * h + lo, Q, it)
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    mauvaises, vol = controle(V, T)
    if vol < 0:
        T = T[:, ::-1]
        vol = -vol
    ecrire_stl(dst, V[T])
    print(f"[remodelage] quads={len(Q)} triangles={len(T)} aretes_non_manifold={mauvaises} "
          f"volume={vol / 1000:.2f} cm3 dimensions={np.round(V.max(0) - V.min(0), 1)} mm")
