"""Construit le squelette (rig) de la figure planche à partir du STL de base v5.

Sortie : rig.json
  v      : sommets de base (x,y,z à plat)
  f      : faces (indices)
  bones  : [{name, head:[x,y,z], tail:[x,y,z]}]
  w      : par sommet, liste [[os, poids], ...] (poids normalisés)
  morphs : {nom: {i:[indices], d:[dx,dy,dz,...]}}  déplacements en mm pour la valeur 10

Repère : X = des pieds (0) vers la tête (150), Y = largeur, Z = vers le haut (sol = 0).
Le personnage est face au sol : le dos regarde +Z, le ventre -Z.
"""
import json, sys
import numpy as np
import trimesh

SRC = sys.argv[1]
OUT = sys.argv[2]

m = trimesh.load(SRC)
# Jonction poignet / avant-bras : lissage local (Taubin, même topologie) pour supprimer
# la languette et le bord dentelé du bas de l'avant-bras.
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from wrist_fix import fix_wrists
m, _ = fix_wrists(m)
V = m.vertices.copy()
F = m.faces.copy()
X, Y, Z = V.T
aY = np.abs(Y)
N = len(V)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def band(x, a, b, c, d):
    return ss(a, b, x) * (1 - ss(c, d, x))


# ---------------------------------------------------------------- articulations
J = {
    'C7':    (125.0, 0.0, 42.0),   # base du cou
    'atlas': (131.0, 0.0, 39.5),   # pivot de la tête (base du crâne)
    'T7':    (110.0, 0.0, 43.0),   # milieu du dos (entre les omoplates)
    'T12':   (101.0, 0.0, 43.0),   # charnière dos / lombaires
    'L5':    (91.0, 0.0, 42.5),    # charnière lombaires / bassin (ceinture du short)
    'hip':   (82.0, 0.0, 38.0),    # têtes fémorales (jambes collées : un seul axe)
    'coccyx': (72.0, 0.0, 41.0),
    'knee':  (53.0, 0.0, 38.0),
    'ankle': (20.0, 0.0, 38.5),
    'toe':   (0.0, 0.0, 38.5),
    'head_top': (150.0, 0.0, 38.0),
}
for s, sg in (('R', -1), ('L', 1)):
    J['scap' + s] = (113.0, sg * 8.0, 42.0)
    J['sh' + s] = (119.0, sg * 15.0, 33.0)
    J['el' + s] = (110.5, sg * 14.5, 18.5)
    J['wr' + s] = (101.0, sg * 14.5, 4.5)
    J['hd' + s] = (88.0, sg * 17.0, 0.8)

BONES = [  # nom, tête, queue, parent
    ('chest', 'T7', 'C7', None),
    ('head', 'atlas', 'head_top', 'chest'),
    ('thorax', 'T7', 'T12', 'chest'),
    ('lumbar', 'T12', 'L5', 'thorax'),
    ('pelvis', 'L5', 'coccyx', 'lumbar'),
    ('thigh', 'hip', 'knee', 'pelvis'),
    ('shin', 'knee', 'ankle', 'thigh'),
    ('foot', 'ankle', 'toe', 'shin'),
]
for s in 'RL':
    BONES += [
        ('scap' + s, 'scap' + s, 'sh' + s, 'chest'),
        ('humerus' + s, 'sh' + s, 'el' + s, 'scap' + s),
        ('forearm' + s, 'el' + s, 'wr' + s, 'humerus' + s),
        ('hand' + s, 'wr' + s, 'hd' + s, 'forearm' + s),
    ]
BI = {b[0]: i for i, b in enumerate(BONES)}
W = np.zeros((N, len(BONES)))
P = {k: np.array(v) for k, v in J.items()}


def seg_param(p, a, b):
    """param t (non borné) et distance au segment [a,b]"""
    ab = b - a
    t = ((p - a) @ ab) / (ab @ ab)
    tc = np.clip(t, 0, 1)
    d = np.linalg.norm(p - (a + tc[:, None] * ab), axis=1)
    return t, d


# ---------------------------------------------------------------- bras
arm_w = np.zeros(N)            # part totale du bras (le reste va au tronc)
for s, sg in (('R', -1), ('L', 1)):
    side = (Y * sg) > 6
    pts = [P['sh' + s], P['el' + s], P['wr' + s], P['hd' + s]]
    lens = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(3)]
    cum = np.concatenate([[0], np.cumsum(lens)])
    best_d = np.full(N, 1e9)
    best_s = np.zeros(N)
    for i in range(3):
        t, d = seg_param(V, pts[i], pts[i + 1])
        tc = np.clip(t, 0, 1) if i > 0 else np.clip(t, -0.6, 1)
        sabs = cum[i] + tc * lens[i]
        better = d < best_d
        best_d = np.where(better, d, best_d)
        best_s = np.where(better, sabs, best_s)
    cand = side & (best_d < 9) & (X > 83) & (Z < 37)
    # près de l'épaule, le bras se fond dans le moignon de l'épaule
    a_share = cand * ss(-1.5, 5.0, best_s) * ss(37, 31, Z)
    # main (en dessous du poignet), avant-bras, humérus
    sw, se = cum[2], cum[1]
    w_hand = ss(sw - 2.5, sw + 2.5, best_s)
    w_fore = ss(se - 2.5, se + 2.5, best_s) * (1 - w_hand)
    w_hum = 1 - w_hand - w_fore
    # les mains posées au sol restent entièrement sur l'os main
    flat = (Z < 3.5) & side
    a_share = np.where(flat, 1.0, a_share)
    w_hand = np.where(flat, 1.0, w_hand)
    w_fore = np.where(flat, 0.0, w_fore)
    w_hum = np.where(flat, 0.0, w_hum)
    W[:, BI['hand' + s]] += a_share * w_hand
    W[:, BI['forearm' + s]] += a_share * w_fore
    W[:, BI['humerus' + s]] += a_share * w_hum
    arm_w = np.maximum(arm_w, a_share)

body_w = 1 - arm_w

# ---------------------------------------------------------------- tronc / jambes par la position le long du corps
# frontière hanche oblique : pli fessier en haut (X≈71), pli de l'aine en dessous (X≈86)
hipX = np.interp(Z, [28, 49], [86, 71])
w_leg = 1 - ss(hipX - 4, hipX + 4, X)          # 1 = cuisse et en dessous
w_foot = 1 - ss(14, 24, X)
w_shin = (1 - ss(50, 56, X)) - w_foot
w_thigh = w_leg - (1 - ss(50, 56, X))
w_thigh = np.clip(w_thigh, 0, 1)
w_shin = np.clip(w_shin, 0, 1)
up = 1 - w_leg                                  # bassin et au-dessus
w_pel = up * (1 - ss(88, 94, X))
w_lum = up * ss(88, 94, X) * (1 - ss(98, 104, X))
w_tho = up * ss(98, 104, X) * (1 - ss(107, 113, X))
w_che = up * ss(107, 113, X) * (1 - ss(126, 134, X))
w_head = up * ss(126, 134, X)

# omoplates : le haut du dos côté épaules suit l'omoplate
for s, sg in (('R', -1), ('L', 1)):
    sc = band(X, 103, 110, 124, 129) * ss(7, 13, Y * sg) * ss(26, 31, Z)
    W[:, BI['scap' + s]] += body_w * sc
w_scap_tot = W[:, BI['scapR']] + W[:, BI['scapL']]
rest = body_w - w_scap_tot
tot = w_foot + w_shin + w_thigh + w_pel + w_lum + w_tho + w_che + w_head
for name, w in (('foot', w_foot), ('shin', w_shin), ('thigh', w_thigh), ('pelvis', w_pel),
                ('lumbar', w_lum), ('thorax', w_tho), ('chest', w_che), ('head', w_head)):
    W[:, BI[name]] += rest * w / tot

W /= W.sum(1, keepdims=True)
assert np.isfinite(W).all()

# ---------------------------------------------------------------- morphs (volume) : déplacements pour la valeur +10
morphs = {}


def add(name, D):
    D = np.where(np.abs(D) < 1e-4, 0, D)
    idx = np.nonzero(np.abs(D).sum(1))[0]
    morphs[name] = {'i': idx.tolist(), 'd': np.round(D[idx], 4).ravel().tolist()}


def radial(a, b):
    t, _ = seg_param(V, a, b)
    ab = (b - a) / np.linalg.norm(b - a)
    proj = a + np.outer(np.clip(t, -0.2, 1.2), b - a)
    r = V - proj
    r -= np.outer(r @ ab, ab)
    rn = np.linalg.norm(r, axis=1, keepdims=True)
    return t, r / np.maximum(rn, 1e-6), rn[:, 0], ab


def limb_dir(ab, d):
    """direction d rendue perpendiculaire à l'axe du membre"""
    d = np.array(d, float)
    d -= (d @ ab) * ab
    return d / np.linalg.norm(d)


zero = np.zeros((N, 3))
D_bic, D_tri, D_fore, D_arm, D_del = zero.copy(), zero.copy(), zero.copy(), zero.copy(), zero.copy()
for s in 'RL':
    wh = W[:, BI['humerus' + s]]
    wf = W[:, BI['forearm' + s]]
    t, rh, rn, ab = radial(P['sh' + s], P['el' + s])
    ant = limb_dir(ab, (1, 0, 0))    # pli du coude vers la tête (doigts vers les pieds)
    c = rh @ ant
    # biceps : face avant, ventre du muscle aux 2/3 de l'humérus
    D_bic += (wh * np.clip(c, 0, 1) ** 1.5 * np.exp(-((t - 0.6) / 0.25) ** 2))[:, None] * rh * 1.6
    # triceps : face arrière, plus haut et plus long
    D_tri += (wh * np.clip(-c, 0, 1) ** 1.3 * np.exp(-((t - 0.42) / 0.3) ** 2))[:, None] * rh * 1.6
    D_arm += (wh * band(t, -0.1, 0.15, 0.9, 1.1))[:, None] * rh * 1.0
    t2, rf, _, ab2 = radial(P['el' + s], P['wr' + s])
    D_fore += (wf * np.exp(-((t2 - 0.25) / 0.35) ** 2))[:, None] * rf * 1.2
    D_arm += (wf * band(t2, -0.1, 0.1, 0.85, 1.0))[:, None] * rf * 0.8
    # deltoïde : calotte autour de la tête de l'humérus
    dv = V - P['sh' + s]
    dn = np.linalg.norm(dv, axis=1)
    outward = np.clip((Y * (1 if s == 'L' else -1) - 11) / 4, 0, 1)
    D_del += (np.exp(-(dn / 6.5) ** 2) * outward * (Z > 24))[:, None] * dv / np.maximum(dn, 1e-6)[:, None] * 1.8
add('biceps', D_bic)
add('triceps', D_tri)
add('avantbras', D_fore)
add('bras', D_arm)
add('deltoides', D_del)

# mollets : face postérieure (dos de la jambe = +Z), ventre du muscle à 30 % sous le genou
t, rs, _, ab = radial(P['knee'], P['ankle'])
post = limb_dir(ab, (0, 0, 1))
D = (W[:, BI['shin']] * np.clip(rs @ post, 0, 1) ** 1.2 * np.exp(-((t - 0.3) / 0.22) ** 2))[:, None] * rs * 2.2
add('mollets', D)
# cuisses : tout autour, plus marqué devant (quadriceps = -Z) et au milieu
t, rt, _, ab = radial(P['hip'], P['knee'])
D = (W[:, BI['thigh']] * band(t, -0.4, 0.0, 0.8, 1.05) * (0.6 + 0.4 * np.clip(-(rt @ post), 0, 1)))[:, None] * rt * 1.8
add('cuisses', D)
# fessiers : volume sur le dessus du bassin
g = band(X, 64, 72, 84, 91) * ss(40, 46, Z) * ss(15, 9, aY)
add('fessiers', np.c_[-0.4 * g, np.sign(Y) * 0.3 * g, 2.2 * g])
# largeur du bassin (+10 = +15 %)
g = band(X, 60, 68, 88, 96) * (Z > 26)
add('bassin', np.c_[0 * g, Y * 0.15 * g, 0 * g])
# dorsaux : flancs sous les aisselles
g = band(X, 94, 102, 114, 121) * ss(8, 13, aY) * band(Z, 27, 31, 42, 47) * body_w
add('dorsaux', np.c_[0 * g, np.sign(Y) * 2.2 * g, -0.3 * g])
# ventre rentré (gainage) : le dessous de l'abdomen remonte
g = band(X, 84, 92, 104, 112) * ss(36, 30, Z) * ss(13, 8, aY) * body_w
add('ventre', np.c_[0 * g, 0 * g, 1.8 * g])
# haut du dos : bosse entre les omoplates (protraction) + colonne pleine
top = ss(36, 42, Z) * body_w
prof = np.interp(X, [96, 104, 110, 118, 122, 126], [0, 0.45, 0.85, 1.0, 0.6, 0])
g = prof * top * ss(14, 4, aY)
g2 = np.interp(X, [100, 108, 120, 125.5], [0, 1, 1, 0]) * top * ss(6, 0, aY)
add('bosse', np.c_[0 * g, 0 * g, 3.0 * g + 1.2 * g2])

# ---------------------------------------------------------------- short
not_arm = (arm_w < 1e-6) & (Z > 24)
zone_hem = np.nonzero(not_arm & (X > 49) & (X < 75))[0]          # ourlet : glisse le long de la cuisse
zone_waist = np.nonzero(not_arm & (X > 79) & (X < 103))[0]       # ceinture : glisse le long du tronc
shell = not_arm & (X >= 63.47) & (X <= 91.6)                      # tissu du short (anneaux extérieurs compris)
cy, cz = 0.0, 38.5
ry, rz = Y - cy, Z - cz
rr = np.sqrt(ry ** 2 + rz ** 2)
rad = np.c_[np.zeros(N), ry / np.maximum(rr, 1e-6), rz / np.maximum(rr, 1e-6)]
# ampleur : le tissu s'éloigne du corps, la ceinture reste ajustée
g = shell * (1 - ss(86, 91.6, X))
add('short_ampleur', rad * (1.6 * g)[:, None])
# évasement : le bas des jambes du short s'ouvre
g = shell * (1 - ss(64, 80, X))
add('short_evasement', rad * (2.6 * g)[:, None])

out = {
    'v': [float('%.5f' % x) for x in V.ravel()],
    'f': F.ravel().tolist(),
    'bones': [{'name': b[0], 'head': J[b[1]], 'tail': J[b[2]], 'parent': b[3]} for b in BONES],
    'w': [[[int(j), round(float(W[i, j]), 4)] for j in np.nonzero(W[i] > 0.002)[0]] for i in range(N)],
    'morphs': morphs,
    'zones': {'hem': zone_hem.tolist(), 'waist': zone_waist.tolist()},
}
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('bones', len(BONES), 'morphs', {k: len(v['i']) for k, v in morphs.items()})
# contrôle : os dominant par sommet
dom = W.argmax(1)
for i, b in enumerate(BONES):
    print('%-10s %4d sommets' % (b[0], (dom == i).sum()))
