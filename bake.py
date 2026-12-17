"""Bake short-range diffuse occlusion only. Direct lighting stays with the runtime."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'.tools'))
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
import numpy as np
def occlude(scene,skip):
 meshes=[m for m in scene.geometry.values() if m.visual.material.name[-6:] not in skip]
 if not meshes:return
 rt=EmbreeScene()
 shapes=[TriangleMesh(rt,m.vertices.astype('f'),m.faces.astype('i')) for m in meshes]
 p=np.vstack([m.vertices for m in meshes]).astype('f')
 n=np.vstack([m.vertex_normals for m in meshes]).astype('f')
 origins=p+.0012*n
 acc=np.zeros(len(p))
 count=40
 for j in range(count):
  a=j*2.399963
  z=2*(j+.5)/count-1
  r=np.sqrt(1-z*z)
  d=n+np.array([r*np.cos(a),z,r*np.sin(a)],dtype='f')
  d/=np.maximum(1e-6,np.linalg.norm(d,axis=1,keepdims=True))
  dist=rt.run(origins,d,output=1)['tfar']
  acc+=np.maximum(0,1-dist/.21)**2
 shade=np.clip(1-.94*acc/count,.27,1)
 rgb=np.stack([shade**1.28,shade**1.09,shade,np.ones(len(p))],axis=1)
 i=0
 for m in meshes:
  m.visual.vertex_attributes['color']=np.round(255*rgb[i:i+len(m.vertices)]).astype('uint8')
  i+=len(m.vertices)
