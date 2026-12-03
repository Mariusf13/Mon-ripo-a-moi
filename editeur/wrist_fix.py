import numpy as np, trimesh
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def fix_wrists(m, iters=25):
    V=m.vertices.copy()
    nb=m.vertex_neighbors
    w=np.zeros(len(V))
    for sg in (-1,1):
        wr=np.array([101.0,sg*14.5,4.5])
        d=np.linalg.norm(V-wr,axis=1)
        side=(V[:,1]*sg>8)
        # zone de jonction : du haut du poignet (Z≈4) au bas de l'avant-bras (Z≈15), pas la paume
        w=np.maximum(w, side*ss(3.2,5.5,V[:,2])*(1-ss(13,17,V[:,2]))*(1-ss(9,12,d)))
    idx=np.nonzero(w>0)[0]
    for it in range(iters):
        for lam in (0.5,-0.53):
            L=np.array([V[nb[i]].mean(0)-V[i] if len(nb[i]) else np.zeros(3) for i in idx])
            V[idx]+= (lam*w[idx])[:,None]*L
    out=m.copy();out.vertices=V
    return out, w
if __name__=='__main__':
    import sys
    m=trimesh.load(sys.argv[1]);o,w=fix_wrists(m);o.export(sys.argv[2]);print('moved',(w>0).sum(),'max disp',np.linalg.norm(o.vertices-m.vertices,axis=1).max(),'watertight',o.is_watertight)
