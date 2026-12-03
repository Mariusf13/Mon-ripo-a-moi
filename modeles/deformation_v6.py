import numpy as np, trimesh, sys, json
P=dict(glute=0.70, hump=3.5, shoulder_down=1.5, leg_deg=3.0, spine=1.5, abs_in=1.0)
if len(sys.argv)>2: P.update(json.loads(sys.argv[2]))
m=trimesh.load('modeles/planche_perso_mains_au_sol_v5_BASE.stl')
V=m.vertices.copy(); X,Y,Z=V.T.copy()
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def band(x,a,b,c,d): return ss(a,b,x)*(1-ss(c,d,x))
body=Z>26  # exclude arms/hands below torso
# 1) Retroversion : fessiers aplatis (bassin bascule, fessiers serrés)
zc=38.5
w=band(X,58,68,86,96)*(Z>zc)*body
s=1-(1-P['glute'])*w
V[:,2]=np.where(w>0, zc+(Z-zc)*s, V[:,2])
# abdos rentrés (dessous du bassin / bas ventre remonte légèrement)
w=band(X,80,88,100,110)*ss(36,30,Z)*(Z>26)*ss(13,8,np.abs(Y))
V[:,2]+=P['abs_in']*w
# 2) Protraction : haut du dos arrondi (bosse thoracique), épaules vers le sol
top=ss(36,42,Z)
prof=np.interp(X,[80,90,100,108,116,124,132],[0,1.2,2.0,3.3,3.8,2.4,0])/3.8
w=prof*top*ss(14,4,np.abs(Y))
V[:,2]+=P['hump']*w
# colonne : combler le sillon central (omoplates écartées)
w=np.interp(X,[96,106,122,130],[0,1,1,0])*top*ss(6,0,np.abs(Y))
V[:,2]+=P['spine']*w
w=band(X,104,112,122,128)*ss(11,16,np.abs(Y))*ss(28,36,Z)
V[:,2]-=P['shoulder_down']*w
# 3) Jambes : rotation autour de la hanche pour alignement (pieds légèrement remontés)
hx,hz=86.0,38.5
th=np.radians(P['leg_deg'])*(1-ss(76,92,X))*body
rx=V[:,0]-hx; rz=V[:,2]-hz; c=np.cos(th); s_=np.sin(th)
V[:,0]=hx+c*rx+s_*rz; V[:,2]=hz-s_*rx+c*rz
m.vertices=V
out=sys.argv[1]; m.export(out)
print('watertight',m.is_watertight,'bounds',m.bounds.round(1).tolist())
