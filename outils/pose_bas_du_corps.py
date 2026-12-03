import trimesh,numpy as np,sys,json
src,dst=sys.argv[1],sys.argv[2]
# articulations (pivot x, pivot z, demi-largeur de transition, angle °) de la tête vers les pieds
joints=json.loads(sys.argv[3])
m=trimesh.load(src); v=m.vertices.copy(); x0=v[:,0].copy(); z0=v[:,2].copy()
def smooth(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def rot(p,piv,a):
    dx=p[:,0]-piv[0]; dz=p[:,2]-piv[1]; c,s=np.cos(a),np.sin(a)
    q=p.copy(); q[:,0]=piv[0]+dx*c-dz*s; q[:,2]=piv[1]+dx*s+dz*c; return q
mask=(x0<96)&(z0>24)   # bas du corps uniquement, bras/mains exclus
pivs=[np.array([[j['x'],0,j['z']]]) for j in joints]
for i,j in enumerate(joints):
    p=pivs[i][0]; px,pz=p[0],p[2]
    w=smooth((j['x']+j['h']-x0)/(2*j['h']))
    a=np.radians(j['deg'])*w
    sel=mask&(w>0)
    v[sel]=rot(v[sel],(px,pz),a[sel][:,None].T[0] if False else 0) if False else v[sel]
    # rotation à angle variable
    dx=v[sel,0]-px; dz=v[sel,2]-pz; c,s=np.cos(a[sel]),np.sin(a[sel])
    v[sel,0]=px+dx*c-dz*s; v[sel,2]=pz+dx*s+dz*c
    # déplacer les pivots suivants (côté pieds, poids 1)
    for k in range(i+1,len(joints)): pivs[k]=rot(pivs[k],(px,pz),np.radians(j['deg']))
m.vertices=v
print('watertight',m.is_watertight,'bounds',m.bounds.round(1).tolist())
m.export(dst)
