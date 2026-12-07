"""Remplace la tête du corps v5 par la nouvelle tête (cou raccordé), résultat étanche."""
import sys, os
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_head import build

SRC, OUT = sys.argv[1], sys.argv[2]
body = trimesh.load(SRC)

# 1) tête dans le repère du corps : sommet du crâne vers +X, visage vers le sol (-Z), largeur sur Y
ORIGIN = np.array([138.5, 0.0, 38.5])
R = np.array([[0, 1, 0],    # X_corps = y_tête
              [1, 0, 0],    # Y_corps = x_tête
              [0, 0, -1]])  # Z_corps = -z_tête
head = build()
head.vertices = head.vertices @ R.T + ORIGIN
if np.linalg.det(R) < 0:
    head.faces = head.faces[:, ::-1]

# 2) cou : anneaux successifs, de la section du corps (trapèzes) à un cou rond qui entre dans la tête
CUT = 126.5
sec = body.section(plane_origin=[CUT, 0, 0], plane_normal=[1, 0, 0])
loops = [sec.vertices[e.points] for e in sec.entities]
base = max(loops, key=lambda q: np.ptp(q[:, 1]))
c = base.mean(0)
NA = 24
ang = np.linspace(0, 2 * np.pi, NA, endpoint=False)
bang = np.arctan2(base[:, 2] - c[2], base[:, 1] - c[1])
brad = np.hypot(base[:, 2] - c[2], base[:, 1] - c[1])
o = np.argsort(bang)
rb = np.interp(ang, bang[o], brad[o], period=2 * np.pi) * 1.02       # rayon de la base par angle
neck_c = np.array([0.0, 39.6])                                      # (Y, Z) du centre du cou
ry, rz = 5.4, 5.0
rn = 1 / np.sqrt((np.cos(ang) / ry) ** 2 + (np.sin(ang) / rz) ** 2)  # ellipse du cou
xs = [CUT - 0.6, 127.4, 128.5, 129.6, 130.8, 132.0, 133.8]
prof = [0.0, 0.2, 0.42, 0.65, 0.85, 0.97, 1.0]
rings = []
for x, t in zip(xs, prof):
    cy = c[1] * (1 - t) + neck_c[0] * t
    cz = c[2] * (1 - t) + neck_c[1] * t
    r = rb * (1 - t) + rn * t
    rings.append(np.c_[np.full(NA, x), cy + r * np.cos(ang), cz + r * np.sin(ang)])
V = np.vstack(rings + [[[xs[0], c[1], c[2]]], [[xs[-1], neck_c[0], neck_c[1]]]])
F = []
for k in range(len(rings) - 1):
    for i in range(NA):
        a0, a1 = k * NA + i, k * NA + (i + 1) % NA
        b0, b1 = a0 + NA, a1 + NA
        F += [[a0, b0, b1], [a0, b1, a1]]
cb, ct = len(V) - 2, len(V) - 1
for i in range(NA):
    F.append([cb, (i + 1) % NA, i])
    F.append([ct, (len(rings) - 1) * NA + i, (len(rings) - 1) * NA + (i + 1) % NA])
neck = trimesh.Trimesh(V, F)
neck.fix_normals()
assert neck.is_watertight and neck.volume > 0

# 3) on retire l'ancienne tête et on assemble
box = trimesh.creation.box(bounds=[[CUT, -12.5, 15], [170, 12.5, 65]])
res = trimesh.boolean.difference([body, box], engine='manifold')
res = trimesh.boolean.union([res, neck, head], engine='manifold')
res.merge_vertices()
parts = res.split(only_watertight=False)
print('étanche', res.is_watertight, 'morceaux', len(parts), 'faces', len(res.faces),
      'dont tête+cou ~', int((res.triangles_center[:, 0] > CUT).sum()))
print('bornes', res.bounds.round(2).tolist())
res.export(OUT)
