import trimesh,numpy as np,sys
src,dst=sys.argv[1],sys.argv[2]
knee_deg,ankle_deg=float(sys.argv[3]),float(sys.argv[4])
m=trimesh.load(src); v=m.vertices.copy(); x0=v[:,0].copy()
def smooth(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def bend(v,xw,pivot,deg,half):
    # poids 1 côté pieds (x < pivot-half), 0 au-delà de pivot+half
    w=smooth((pivot[0]+half-xw)/(2*half))
    a=np.radians(deg)*w
    dx=v[:,0]-pivot[0]; dz=v[:,2]-pivot[1]
    c,s=np.cos(a),np.sin(a)
    out=v.copy(); out[:,0]=pivot[0]+dx*c-dz*s; out[:,2]=pivot[1]+dx*s+dz*c
    return out
mask=x0<62  # jambes uniquement
knee=(49.0,38.0); ankle=(20.0,38.0)
v2=v.copy()
v2[mask]=bend(v[mask],x0[mask],knee,knee_deg,5)
# position de la cheville après flexion du genou
a=np.radians(knee_deg); ax=knee[0]+(ankle[0]-knee[0])*np.cos(a); az=knee[1]+(ankle[0]-knee[0])*np.sin(a)
v2[mask]=bend(v2[mask],x0[mask],(ax,az),ankle_deg,4)
m.vertices=v2
print('watertight',m.is_watertight,'bounds',m.bounds.round(1).tolist())
m.export(dst)
