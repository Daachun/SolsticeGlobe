"""Build bevelled type solids in cap-height coordinates, one movable joint per character.
Requires the typeface in a local PICO Spatial Editor install. No font is embedded.
"""
from pathlib import Path
from PIL import Image
import os,sys
sys.path.insert(0,str(Path(__file__).parent/'.tools'))
import numpy as np, trimesh as tr
from shapely import Polygon,Point,LineString,GeometryCollection,orient_polygons,constrained_delaunay_triangles
from shapely.affinity import translate
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

class Outline(BasePen):
 def __init__(self,glyphs):
  super().__init__(glyphs)
  self.contours=[]
 def _moveTo(self,p):self.current=[np.array(p)]
 def _lineTo(self,p):self.current.append(np.array(p))
 def _qCurveToOne(self,p,end):
  a=self.current[-1]
  b,c=np.array(p),np.array(end)
  steps=int(np.clip(np.ceil(np.sqrt(np.linalg.norm(a+c-2*b)/3.3)),3,12))
  for t in np.linspace(0,1,steps+1)[1:]:
   self.current.append((1-t)**2*a+2*t*(1-t)*b+t*t*c)
 def _curveToOne(self,p,q,end):
  a=self.current[-1]
  b,c,d=map(np.array,(p,q,end))
  for t in np.linspace(0,1,10)[1:]:
   self.current.append((1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d)
 def _closePath(self):
  if len(self.current)>2:self.contours.append(Polygon(np.array(self.current)/700.).buffer(0))
 def shape(self):
  poly=GeometryCollection()
  for c in self.contours:poly=poly.symmetric_difference(c)
  return poly.simplify(.0016,preserve_topology=True)

def emblem():
 # A raised circular ribbon and the point of light it curls around.
 tt=np.linspace(0,1,31)[:,None]
 b=(1-tt)**3*np.array([-.48,.617])+3*tt*(1-tt)**2*np.array([-.045,.94])+3*(1-tt)*tt**2*np.array([.12,.101])+tt**3*np.array([.48,.40])
 ring=Point(0,.5).buffer(.571,quad_segs=31).difference(Point(0,.5).buffer(.456,quad_segs=31))
 return ring.union(LineString(b).buffer(.060)).union(Point(-.202,.438).buffer(.066,quad_segs=11))

def bevel(shape,edge=.022):
 # Extrusion side, three curved bevel strips and two solid caps. Bound the miter
 # of sharp corners so that counters in "a", "P" and "e" stay open.
 verts=[];normals=[];faces=[]
 half=.072
 def add(points,ns):
  start=len(verts)
  verts.extend(points)
  normals.extend(ns)
  return start+np.arange(len(points))
 for poly in getattr(shape,'geoms',[shape]):
  poly=orient_polygons(poly)
  loops=[]
  for contour in [poly.exterior,*poly.interiors]:
   p=np.array(contour.coords[:-1])
   d=np.roll(p,-1,axis=0)-p
   d=d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1.e-9)
   m=np.stack([d[:,1],-d[:,0]],axis=1)
   prev=np.roll(m,1,axis=0)
   n=prev+m
   n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-9)
   # The front cap uses the typeface's own outline. Add the fillet outwards.
   offset=n/np.maximum(np.sum(n*m,axis=1,keepdims=True),.59)
   for sign in [-1,1]:
    last=None
    for angle in [0.,np.pi/6,np.pi/3,np.pi/2]:
     xy=p+edge*np.cos(angle)*offset
     z=np.full(len(p),sign*(half-edge+edge*np.sin(angle)))
     u=add(np.c_[xy,z],np.c_[n*np.cos(angle),np.full(len(p),sign*np.sin(angle))])
     if last is None:
      if sign<0:bottom=u
      else:last=bottom
     if last is not None:
      a,b=(last,u) if sign==1 else (u,last)
      faces.extend(np.c_[a,np.roll(a,-1),b])
      faces.extend(np.c_[np.roll(a,-1),np.roll(b,-1),b])
     last=u
  tris=constrained_delaunay_triangles(poly)
  for side in (1,-1):
   for tri in tris.geoms:
    pts=np.array(orient_polygons(tri).exterior.coords[:3])[::side]
    i=add(np.c_[pts,[side*half]*3],[[0.,0.,side]]*3)
    faces.append(i)
 m=tr.Trimesh(vertices=np.array(verts),faces=np.array(faces),vertex_normals=np.array(normals),process=False)
 m.merge_vertices(merge_norm=False)
 return m


def build(out,nodes):
 default=Path(os.environ['LOCALAPPDATA'])/'PICO/sdk/6.3/editor/resources/font/PICOSansVFESC.ttf'
 face=TTFont(os.environ.get("PICO_SANS",str(default)))
 glyphs=face.getGlyphSet(location={'wght':627.,'wdth':100.})
 scene=tr.Scene()
 for layer,line in enumerate(['Daachun','@ PICO Space Pro']):
  glyphRun=[]
  cursor=0.
  for c in line:
   if c==' ':
    cursor+=.305
    continue
   if c=='@':
    poly=emblem()
   else:
    pen=Outline(glyphs)
    glyphs[face.getBestCmap()[ord(c)]].draw(pen)
    poly=pen.shape()
   left,_,right,_=poly.bounds
   width=right-left
   glyphRun.append((translate(poly,xoff=-(left+right)/2,yoff=-.5),cursor+width/2))
   cursor+=width+.224
  total=cursor-.224
  cap=.197 if not layer else .135
  print(line,'arc',round(total*cap/1.105,3))
  for i,(poly,center) in enumerate(glyphRun):
   name=('OrbitB' if layer else 'OrbitA')+str(i).zfill(2)
   m=bevel(poly)
   x,y,z=m.vertices.T
   station=center-total/2
   # The author unravels left-to-right. The second run builds in its wake.
   seed=.5+.65*(station+x)/total+.118*y+.067*np.sin(18*y+7*x)+.043*np.sin(57*x+34*y+11*z)
   alpha=np.clip(seed if not layer else 1.-seed,.05,.95)
   # Lacquered side walls and a brighter, gently graded metallic face.
   faceOn=np.abs(m.vertex_normals[:,2])
   flatness=np.clip((faceOn-.75)*4,0,1)
   u=.05+.9*flatness
   v=.5+.53*y+.097*x+.059*np.sin(station*9+4*x)
   hues=(['71320f','d28e32','ffedb5','e9a64c','fff9d4','ffda7b','fff3bb'] if not layer else
         ['103474','177dce','92e1ff','46bcff','bbf8ff','59c8ff','b3fcff'] if i==0 else
         ['194065','73a2c0','d8fcff','9cc5db','ffffff','cfebff','fcfbf8'])
   keys=[-.04,.14,.32,.394,.46,.80,.99]
   palette=np.array([list(bytes.fromhex(k)) for k in hues])
   dye=np.stack([np.interp(np.linspace(1,0,128),keys,t) for t in palette.T],1)
   texels=np.stack([np.tile(dye[0]*.67,(128,1)),dye*.79,dye],1)
   tex=Image.fromarray(np.uint8(np.clip(texels,0,255)))
   material=tr.visual.material.PBRMaterial(name=name,baseColorFactor=[255]*4,
     metallicFactor=.62,roughnessFactor=.244,alphaMode="MASK",alphaCutoff=.01,
     emissiveTexture=tex,emissiveFactor=[.68]*3,baseColorTexture=tex)
   m.visual=tr.visual.TextureVisuals(material=material,uv=np.c_[u,np.clip(v,.02,.98)])
   m.visual.vertex_attributes['color']=np.uint8(np.rint(np.stack([x*0+1]*3+[alpha],1)*255))
   m.apply_scale(cap)
   initial=np.eye(4)
   initial[0,3]=station*cap
   scene.add_geometry(m,node_name=name,geom_name=name,transform=initial)
 path='assets/orbital.glb'
 (out/path).write_bytes(tr.exchange.gltf.export_glb(scene,include_normals=True))
 nodes.append(dict(id='orbital',parent_id=None,selectable=False,transform=dict(position=[0]*3,rotation=[0,0,0,1],scale=[1]*3),mesh=dict(kind='glb',path=path)))
 print('orbital',len(scene.geometry),sum(len(m.faces) for m in scene.geometry.values()))

if __name__=="__main__":
 build(Path('app/src/main/assets'),[])
