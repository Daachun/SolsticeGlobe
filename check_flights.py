"""Apply the JVM-exported flight and joint rotations to the real GLB hulls.

No hand-transcribed animation curves. A hull is sufficient because distance
from the globe centre is convex under each affine joint transform.
"""
from pathlib import Path
import json
import numpy as np
from scipy.spatial import ConvexHull
import trimesh as tr

repo=Path(__file__).parent
base=repo/'app/src/main/assets/assets'
fixtures=repo/'app/build/flight'
joints=(fixtures/'links.txt').read_text().splitlines()
stats={}

def rot(y,r,p):
 cy,sy=np.cos(y),np.sin(y)
 cz,sz=np.cos(r),np.sin(r)
 cx,sx=np.cos(p),np.sin(p)
 return np.stack([cy*cz,sy*sx-cy*sz*cx,sy*cx+cy*sz*sx,
                  sz,cz*cx,-cz*sx,
                  -sy*cz,cy*sx+sy*sz*cx,cy*cx-sy*sz*sx],axis=-1).reshape(-1,3,3)

def points(geometry):
 v=np.asarray(geometry.vertices)
 return v[ConvexHull(v).vertices] if len(v)>4 and np.linalg.matrix_rank(v-v[0])==3 else v

def apply(mat,q):
 return (mat@q[...,None])[...,0]

def measure(name,rows,gate=False):
 scene=tr.load(base/(name+'.glb'),force='scene',process=False)
 if gate:
  zero=np.zeros(len(rows));M=rot(zero,rows[:,13],zero)
  offset=rows[:,9:12];scale=rows[:,12]
 else:
  M=rot(*rows[:,6:9].T)
  offset=rows[:,2:5];scale=rows[:,5]
 offset=offset.copy()
 offset[:,1]-=.53
 matrices={'world':(M*scale[:,None,None],offset)}
 parent=scene.graph.transforms.parents
 def pose(obj):
  if obj not in matrices:
   ancestor=parent[obj]
   R,t=pose(ancestor)
   bind=scene.graph.get(obj,ancestor)[0]
   origin=apply(R,bind[:3,3])+t
   if obj in joints:
    j=14+4*joints.index(obj)
    a,b,c,h=rows[:,j:j+4].T
    local=rot(a,b,c)
    local[:,:,1]*=h[:,None]
    if obj=='Jet':local[:,:,[0,2]]*=np.sqrt(h[:,None,None])
    R=R@local
   matrices[obj]=(R,origin)
  return matrices[obj]
 worst=0;part='';moment=0
 for obj in scene.graph.nodes_geometry:
  M,T=pose(obj)
  v=points(scene.geometry[scene.graph[obj][1]]).T
  # Chunk to keep the audit bounded even with a very complex convex hull.
  for batch in range(0,len(rows),256):
   selection=slice(batch,batch+256)
   vworld=M[selection]@v+T[selection,:,None]
   radii=np.sqrt((vworld*vworld).sum(1)).max(1)
   if radii.max()>worst:
    worst=float(radii.max());part=obj;moment=float(rows[batch+radii.argmax(),0])
 stats[name]=dict(max_radius=round(worst,6),part=part,time=round(moment,4),poses=len(rows))
 print(name,round(worst,5),part,round(moment,3))

for i,name in enumerate(['sleigh','silk','whale','owl']):
 frames=np.fromfile(fixtures/(str(i)+'.bin'),dtype='>f4').astype(float).reshape(-1,14+len(joints)*4)
 assert np.isfinite(frames).all() and len(frames)>2400
 measure(name,frames[frames[:,5]>.002])
 if i==1:measure('vortex',frames[(frames[:,12]>.002)&(frames[:,1]==0)],True)

(repo/'evidence/flight-envelope.json').write_text(json.dumps(stats,indent=2))
assert max(v['max_radius'] for v in stats.values())<.982, 'Visitor intersects inner surface'

