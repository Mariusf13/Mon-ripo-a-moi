import sys, trimesh, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
paths=sys.argv[1].split(','); out=sys.argv[2]; x0,x1=float(sys.argv[3]),float(sys.argv[4])
views=[(0,-90,'côté'),(90,-90,'dessus'),(12,-125,'3/4 arrière')]
fig=plt.figure(figsize=(7*len(views),5*len(paths)))
k=1
for p in paths:
  m=trimesh.load(p)
  for e,a,t in views:
    ax=fig.add_subplot(len(paths),len(views),k,projection='3d',proj_type='ortho');k+=1
    tri=m.vertices[m.faces];n=m.face_normals;L=np.array([0.3,-0.6,0.75]);L/=np.linalg.norm(L)
    s=np.clip(n@L,0,1)*0.65+0.3
    ax.add_collection3d(Poly3DCollection(tri,facecolors=np.c_[s,s,s,np.ones_like(s)],edgecolor=(0,0,0,0.15),linewidth=0.2))
    c=np.array([(x0+x1)/2,0,30]);r=(x1-x0)/2
    ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(-r,r);ax.set_zlim(c[2]-r,c[2]+r);ax.set_box_aspect((1,1,1))
    ax.view_init(e,a);ax.set_title(p.split('/')[-1]+' – '+t)
plt.tight_layout();plt.savefig(out,dpi=80)
