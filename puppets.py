"""Continuous, coloured curve surfaces with named pivots for the four visitors.

Design coordinates are thousandths of one globe radius. Coordinates stay in the
rest pose until AO is baked. Each articulated link becomes a GLB transform node.
"""
from math import pi, sin, cos
from collections import defaultdict
from functools import lru_cache
import numpy as np
import trimesh as tr
from scipy.interpolate import PchipInterpolator as pchip, CubicSpline
from PIL import Image
import json
from pathlib import Path
import sculpt
from compact import compact

I=np.eye(3)
def rx(a):return np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
def ry(a):return np.array([[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]])
def rz(a):return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def rgb(c):
 if type(c)!=str:return np.array(c)
 a=np.frombuffer(bytes.fromhex(c),dtype=np.uint8).astype(float)/255
 return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
def tint(a,b,t):
 w=np.clip(t,0.,1.)[...,None]
 return rgb(a)*(1-w)+rgb(b)*w

def joint(name,origin=(0,0,0),parent='world'):
 global current
 current=name
 if name!='world' and name not in bones:bones[name]=(np.asarray(origin),parent)
def add(v,f,n,c,finish='satin',uv=None):
 v=np.asarray(v)
 color=rgb(c)
 if color.ndim==1:color=np.tile(color,(len(v),1))
 assert len(v)==len(n)==len(color)
 batches[current,finish].append((v*.001,np.asarray(f),sculpt.unit(n),color,uv))

@lru_cache(None)
def unitball(n):
 t,a=np.meshgrid(np.linspace(-pi/2,pi/2,(n//2)+1),np.arange(n)*2*pi/n,indexing='ij')
 v=np.c_[np.cos(t.ravel())*np.cos(a.ravel()),np.sin(t.ravel()),np.cos(t.ravel())*np.sin(a.ravel())]
 j=np.arange(len(v)-n); k=j+1-(j%n==n-1)*n
 return v,np.vstack([np.c_[j[n:],j[n:]+n,k[n:]],np.c_[k[:-n],j[:-n]+n,k[:-n]+n]])

def gem(c,p,r,R=I,n=None,finish='satin'):
 if not n:n=8 if np.max(r)<6 else 10 if np.max(r)<14 else 14 if np.max(r)<23 else 20
 v,f=unitball(n)
 vv=(v*r)@R.T
 palette=tint(rgb(c)*.73,c,v[:,1]*.5+.57)
 add(vv+p,f,(v/r)@R.T,palette,finish)

def sweep(c,points,radii,sides=8,finish='satin',steps=None):
 a=np.array(points,dtype=float)
 if steps:
  s=np.linspace(0,1,len(a));u=np.linspace(0,1,steps)
  a=CubicSpline(s,a)(u)
  radii=pchip(s,radii)(u)
 # Parallel-transport the cross section. A fixed world axis can flip a curved hoof.
 tangent=sculpt.unit(np.gradient(a,axis=0))
 right=[sculpt.unit(np.cross(tangent[0],np.eye(3)[np.argmin(abs(tangent[0]))]))]
 for v in tangent[1:]:right.append(sculpt.unit(right[-1]-v*np.dot(v,right[-1])))
 right=np.asarray(right);up=np.cross(tangent,right)
 theta=np.arange(sides)[None,:,None]*2*pi/sides
 norm=right[:,None,:]*np.cos(theta)+up[:,None,:]*np.sin(theta)
 vertices=a[:,None,:]+norm*np.asarray(radii)[:,None,None]
 f=sculpt.sheet(len(a),sides)
 v=vertices.reshape(-1,3)
 add(v,f,norm.reshape(-1,3),c,finish)

def loft(c,knots,axis=0,rows=22,sides=24,finish='satin'):
 # Smooth profile knots are (longitudinal, centre1, centre2, radius1, radius2).
 # Local coordinates are cyclic so winding and tangent handedness are invariant.
 ks=np.asarray(knots)
 t=np.linspace(ks[0,0],ks[-1,0],rows)
 t=np.unique(np.r_[ks[:,0],t])
 a,b,rx_,ry_=pchip(ks[:,0],ks[:,1:])(t).T
 theta=2*pi*np.arange(sides)/sides
 x=np.broadcast_to(t[:,None],(len(t),sides))
 y=a[:,None]+rx_[:,None]*np.cos(theta)
 z=b[:,None]+ry_[:,None]*np.sin(theta)
 v=np.roll(np.stack([x,y,z],2),axis,axis=2)
 nn=np.cross(np.roll(v,-1,axis=1)-np.roll(v,1,axis=1),np.gradient(v,axis=0))
 vv=v.reshape(-1,3)
 color=c(vv) if callable(c) else c
 add(vv,sculpt.sheet(len(t),sides),nn.reshape(-1,3),color,finish)

def feather(c,tip,start,width,sweepback=0,tilt=0,finish='satin',n=8):
 p=np.asarray(start); d=np.subtract(tip,p)
 # Central rachis, swept leading edge, convex vane, and a tapered tip.
 t,u=np.meshgrid(np.linspace(0,1,n),np.array([-1.,-.45,0,.48,1]),indexing='ij')
 side=sculpt.unit(np.cross([0,0,1],d))
 w=width*np.sin(pi*t)**.61*(1.-t*.32)+.09
 v=p+t[...,None]*d+(w*u+sweepback*t*(1-t))[...,None]*side
 v[...,2]+=(1-u*u)*(.26*w)+tilt*u*w
 f=grids(n,5)
 coords=v.reshape(-1,3)
 front=np.cross(np.gradient(v,axis=0),np.gradient(v,axis=1))
 f=f[:,::-1] if np.mean(front[...,2])<0 else f
 normals=tr.Trimesh(coords,f,process=False).vertex_normals
 base=rgb(c)
 factor=.7+.33*(1-abs(u))+.21*t+.18*np.cos(10*t)
 color=(base*factor[...,None]).reshape(-1,3)
 add(np.vstack([coords,coords]),np.vstack([f,f[:,::-1]+len(coords)]),np.vstack([normals,-normals]),np.vstack([color,color]),finish)

@lru_cache(None)
def grids(rows,n):
 i=np.arange(rows*n).reshape(rows,n)[:-1,:-1].ravel()
 return np.vstack([np.c_[i,i+n,i+1],np.c_[i+1,i+n,i+n+1]])

def store(name,g):
 scene=tr.Scene()
 from bake import occlude
 for label,(pivot,parent) in bones.items():
  p=bones[parent][0] if parent!='world' else np.zeros(3)
  mat=np.eye(4);mat[:3,3]=(pivot-p)*.001
  scene.graph.update(frame_to=label,frame_from=parent,matrix=mat)
 extra={}
 finishes={'satin':(.025,.52),'lacquer':(.065,.23),'gold':(.78,.26),'spark':(.05,.19),'wing':(.15,.34),'water':(.04,.19)}
 for (bone,material),chunks in batches.items():
  vs,fs,ns,cs,uvs=zip(*chunks)
  v,f,n,col=np.vstack(vs),np.vstack([u+i for u,i in zip(fs,np.cumsum([0]+list(map(len,vs))))]),np.vstack(ns),np.vstack(cs)
  m=tr.Trimesh(v,f,vertex_normals=n,process=False)
  metal,rough=finishes[material]
  mat=tr.visual.material.PBRMaterial(name='paint_'+material,baseColorFactor=[255]*4,metallicFactor=metal,roughnessFactor=rough,
      emissiveFactor=[.82,.43,.09] if material=='spark' else None)
  uv=None
  if material=='wing':
   mat.baseColorTexture=wingmap()
   uv=np.vstack(uvs)
  m.visual=tr.visual.TextureVisuals(uv=uv,material=mat)
  key=name+'_'+bone+'_'+material
  scene.add_geometry(m,node_name=key,geom_name=key,parent_node_name=bone)
  extra[key]=(bone,col)
 occlude(scene,set())
 for key,m in scene.geometry.items():
  bone,col=extra[key]
  rgba=m.visual.vertex_attributes['color'].copy()
  rgba[:,:3]=np.clip(rgba[:,:3]*col,1,255).astype('uint8')
  m.visual.vertex_attributes['color']=rgba
  if bone!='world':
   normal=m.vertex_normals.copy()
   m.vertices-=bones[bone][0]*.001
   m.vertex_normals=normal
 path='assets/'+name+'.glb'
 data=compact(tr.exchange.gltf.export_glb(scene,include_normals=True))
 (g['out']/path).write_bytes(data)
 g['nodes'].append(dict(id=name,parent_id=None,selectable=False,transform=dict(position=[0]*3,rotation=[0,0,0,1],scale=[1]*3),mesh=dict(kind="glb",path=path)))
 print(name, sum(len(m.faces) for m in scene.geometry.values()),len(bones),'joints')
 batches.clear();bones.clear()
 joint('world')

batches=defaultdict(list)
bones={}
current='world'
honey='e6a34a'; velvet='b41330'; ivory='fff0d9'; dark='211823'; hazel='a65328'; teal='0f4f4d'
def eye(p,r,direction):
 v=np.array(p);d=np.array(direction)
 gem('160f1d',v,r,n=14,finish='lacquer')
 gem('fffcf3',v+d*r*.78+[0,.32*r,0],r*.28,n=8,finish='spark')


def winter():
 # Bent gilded runners, a handrail following the curved side of the sleigh.
 joint('world')
 loft('812337',[(-261,51,0,2,48),(-247,23,0,40,56),(-221,6,0,27,60),(-152,-4,0,18,59),(-98,1,0,22,52),(-76,15,0,23,47),(-61,38,0,8,43),(-58,42,0,1,41)],rows=24,finish='lacquer')
 for d in [-1,1]:
  z=d*50
  sweep(honey,[[-267,-58,z],[-168,-62,z],[-77,-59,z],[-41,-38,z],[-42,-22,z],[-56,-19,z],[-60,-27,z]],[2,5,5,4,3,2,1],8,'gold',21)
  for x in [-223,-110]:sweep('ab6431',[[x,-60,z],[x-7,-41,z],[x,-15,z]],[4,6,5],8,'gold')
  gem(velvet,[-169,4,d*55],[88,29,9],rz(-.078),n=24,finish='lacquer')
  sweep(honey,[[-263,62,d*48],[-235,37,d*57],[-154,25,d*60],[-87,33,d*52],[-61,61,d*45]],[5]*5,8,'gold',17)
  for k in [-1,1]:
   sweep(honey,[[-170,1,d*64],[-170+28*k,-3,d*64],[-170+45*k,8,d*63],[-170+38*k,14,d*63],[-170+34*k,9,d*63]],[3,2,2,2,.5],6,'gold',9)
  v,f,n=sculpt.bulb_star()
  add(v*21+[-170,5,d*64],f,n,honey,'gold')
 # Burlap sack and drawstring.
 loft('9d4b2a',[(4,0,-224,22,27),(43,0,-224,56,49),(85,0,-226,49,44),(118,0,-235,16,15),(128,0,-234,14,13),(141,0,-238,24,22)],1,16,17)
 gem(honey,[-235,122,0],[19,5,18],finish='gold')
 joint("Santa",[-151,26,0])
 loft(velvet,[(12,0,-145,48,51),(53,0,-142,54,55),(90,0,-139,48,43),(119,0,-134,33,27)],1,14,18)
 gem('23172b',[-138,53,0],[56,11,55])
 gem(honey,[-83,53,0],[5,10,13],finish='gold')
 joint("SantaHead",[-136,117,0],"Santa")
 gem('f3aa79',[-130,146,0],[44,48,47],n=24)
 # Curled tapered locks replace the chain of identical spheres.
 for i in range(13):
  a=i*.255-1.55
  x=-129+35*cos(a);z=40*sin(a)
  sweep(ivory,[[x,139,z],[x+7,122,z],[x+12,99+14*abs(a),z*.91],[x+20,77+23*abs(a),z*.71]],
        [10,12,10,1],9,steps=7)
 for d in [-1,1]:
  eye([-90,153,d*17],4.5,[1,0,d*.44])
  sweep(ivory,[[-88,162,d*9],[-90,166,d*18],[-98,165,d*30]],[2,3,1])
  gem('f78b74',[-95,141,d*25],[6,7,10],ry(-d*.36))
  sweep(ivory,[[-84,137,0],[-78,131,d*14],[-86,129,d*29],[-87,132,d*38]],[7,9,5,1],9,steps=7)
 gem('f38d6c',[-80,142,0],[11,9,10])
 sweep(velvet,[[-133,174,0],[-140,201,0],[-160,221,0],[-187,218,0],[-205,198,0]],[49,39,24,12,2],18,steps=15)
 for i in range(18):
  a=i*pi/9
  gem(ivory,[-134+46*cos(a),175+2*sin(a),47*sin(a)],[11,11,11],n=8)
 gem(ivory,[-205,197,0],14)
 for d,side in [(-1,'L'),(1,'R')]:
  joint('Mitten'+side,[-129,91,d*38],'Santa')
  sweep(velvet,[[-138,95,d*34],[-123,79,d*54],[-107,79,d*56],[-88,99,d*47]],[22,21,19,14],10,steps=8)
  gem(ivory,[-90,95,d*48],[16,11,16],rz(-.76))
  gem(teal,[-81,108,d*47],[15,17,14],rz(-.62))
  gem(teal,[-71,103,d*50],7)
  joint('world')
  sweep('c08b49',[[-82,105,d*46],[-20,56,d*41],[53,42,d*43],[167,79,d*37]],[1.9]*4,6,'gold',14)
 # The reindeer is a separate articulated animal in the harness.
 joint('Deer',[130,23,0])
 def coat(v):return tint('edc896','a35631',(v[:,1]+9)/36)
 loft(coat,[(49,32,0,2,2),(62,27,0,27,29),(82,23,0,41,35),(115,21,0,37,29),(156,23,0,42,35),(176,25,0,32,30),(187,31,0,5,5)],rows=18,sides=20)
 sweep(hazel,[[155,31,0],[170,60,0],[179,87,0],[188,112,0]],[33,34,25,19],17,steps=12)
 sweep('f4d7a9',[[182,8,0],[201,49,0],[205,75,0],[204,101,0]],[1,14,9,2],12)
 sweep(velvet,[[175,71,0],[179,82,0]],[32,30],22,'lacquer')
 gem(honey,[211,64,0],9,finish='gold')
 for d in [-1,1]:
  for i in range(4):
   gem('ffd496',[79+15*i,38+5*sin(i),d*30],3)
  gem(honey,[181,75,d*30],4,finish='gold')
 joint('DeerTail',[59,41,0],'Deer')
 sweep(ivory,[[65,38,0],[49,48,0],[37,61,0]],[10,11,1],9)
 joint('DeerHead',[186,104,0],'Deer')
 loft('b96336',[(162,127,0,3,4),(176,129,0,31,27),(195,126,0,37,34),(214,121,0,30,31),(239,115,0,22,21),(254,116,0,14,17),(261,119,0,4,6)],rows=20,sides=22)
 gem('edcba3',[235,108,0],[27,14,19])
 gem('a40d24',[259,122,0],[11,9.5,13],finish='lacquer')
 gem('ffeebc',[266,126,4],3,finish='spark')
 for d,side in [(-1,'L'),(1,'R')]:
  joint('DeerHead')
  eye([216,134,d*27],6.1,[.48,0,d])
  sweep('633124',[[205,144,d*26],[214,144,d*23],[224,141,d*18]],[2,2,1])
  gem(hazel,[170,151,d*35],[23,10,12],ry(.58*d)@rz(-.49))
  gem('f1967d',[174,154,d*42],[14,7,5],ry(.58*d)@rz(-.49))
  # Swept antler beams. Branches follow their own taper.
  sweep('854422',[[185,151,d*17],[179,171,d*24],[158,188,d*45],[145,211,d*56],[155,234,d*64]],[6,5,4.4,3,.5],8,steps=16)
  for j in range(3):
   x=[151,161,176][j];y=[198,185,172][j];z=d*[51,42,30][j]
   sweep('ad6b37',[[x,y,z],[x+6,y+11,z+4*d],[x+13,y+28-j*3,z+3*d]],[4,3,.5],7,steps=5)
  for j,leg in [(1,'Fore'),(-1,'Rear')]:
   p=np.array([123+j*40,11,d*20])
   knee=p+([16,-40,1*d] if j>0 else [-23,-35,2*d])
   ankle=knee+([28,-9,-1*d] if j>0 else [-21,-17,-1*d])
   foot=ankle+[12*j,-13,0]
   joint(leg+side,p,'Deer')
   sweep(hazel,[p,p+[2*j,-16,0],knee],[17,14,7],10,steps=7)
   gem(hazel,knee,8)
   joint(leg+'Shin'+side,knee,leg+side)
   sweep('713518',[knee,ankle,foot],[7.5,5,6.2],8,steps=6)
   gem('3a1e21',foot,[11,7,7],rz(-.53*j))


@lru_cache(None)
def wingmap():
 # The veins meet at the thorax. Each pearlescent patch has dark margins
 # and a second, smaller row of ivory scales near the scalloped edge.
 y,x=np.mgrid[0:768,0:512];x=x/511*155;y=126-y/767*248
 theta=np.arctan2(y-2,x+1)
 r=np.hypot(x+1,y-2)
 g=np.clip(.48+y/144,0,1)[...,None]
 base=(1-g)*[149,51,206]+g*[18,166,240]
 fan=theta*8.5+.004*r+.22*np.sin(theta*6+r*.05)
 veins=np.clip((np.abs(np.sin(fan))-.06)*7,0,1)
 glint=(.45+.55*np.sin(fan)**2)*np.exp(-((r-73)/57)**2)
 base=base*(.61+glint[...,None]*.61)+glint[...,None]*[26,61,24]
 edge=np.clip((r-31)/47,0,1)
 base=base*(.78+.22*edge[...,None])
 fine=.96+.04*np.cos(r*2.1+theta*19.)
 rgb=(base*fine[...,None])*veins[...,None]+np.array([21,21,47])*(1-veins[...,None])
 return Image.fromarray(np.uint8(np.clip(rgb,0,255)))

def membrane(contour,side):
 # Thin, continuously curved membrane. The raised vein at the leading edge
 # meets the thorax at the creased wing root.
 ctrl=np.asarray(contour)
 fn=CubicSpline(np.linspace(0,1,len(ctrl)+1),np.vstack([ctrl,ctrl[0]]),bc_type='periodic')
 edge=fn(np.arange(50)/50)
 center=ctrl.mean(0)
 t=np.array([.001,.2,.44,.67,.77,.82,.87,.936,.97,1.])[:,None,None]
 pts=center+(edge[None,:,:]-center)*t
 a=pts.reshape(-1,2)
 x,y=a.T
 z=.19*x-.0018*x*x+.00071*x*y+1.5*np.cos(x*.094+y*.036)
 v=np.c_[x*side,y,z]
 f=sculpt.sheet(len(t),50)
 m=tr.Trimesh(v,f,process=False)
 if m.vertex_normals[:,2].mean()<0:m.invert()
 color=tint([1.,1.,1.],[.032,.034,.104],np.repeat(np.clip((t.ravel()-.745)*9,0,1),50))
 tex=np.c_[x/155,(y+122)/248]
 add(np.vstack([v,v]),np.vstack([m.faces,m.faces[:,::-1]+len(v)]),
     np.vstack([m.vertex_normals,-m.vertex_normals]),np.vstack([color,color]),'wing',np.vstack([tex,tex]))
 # Dotted border follows the curve, leaving the soft wing tip intact.
 for i in range(7,39,4):
  j=50*7+i
  for sign in [-1,1]:
   gem(ivory if i%3 else '81efff',v[j]+[0,0,sign*1.5],[3.7,2.9,1.2],n=6)

def spring():
 joint('world')
 loft('23182d',[(-63,0,0,.2,.2),(-44,0,0,5,5),(-12,0,0,8,7),(12,0,0,11,9),(31,0,0,7,7),(39,0,0,1,1)],1,14,12)
 gem('172132',[0,37,0],[11,10,10])
 for i in range(7):
  gem('466686',[0,-6-6*i,3],[7-.39*i,2,5-i*.35],n=8)
 for d,side in [(-1,'L'),(1,'R')]:
  eye([d*7,39,5],4,[d,0,.8])
  joint("Feeler"+side,[d*4,40,0])
  sweep(dark,[[d*4,40,0],[d*9,64,3],[d*23,78,3],[d*29,76,5]],[2.1,1.3,.9,.7],6,steps=10)
  gem(honey,[d*29,76,5],3,n=8,finish='gold')
  joint("Forewing"+side,[d*4,14,0])
  membrane([(4,16),(31,47),(77,90),(125,109),(138,92),(129,51),(130,38),(116,21),(92,10),(54,3),(16,1)],d)
  joint("Hindwing"+side,[d*4,-3,0])
  membrane([(5,4),(59,10),(102,2),(111,-12),(102,-35),(91,-51),(76,-64),(66,-76),(50,-75),(39,-94),(31,-72),(18,-54)],d)

def summer():
 joint('world')
 def skin(p):
  x,y,z=p.T
  hue=tint('16638b','10345b',.38+y/114)
  blend=np.clip(((-y-.06*x+4*np.sin(.036*x))-16)*.105+.52,0,1)
  return tint(hue,'b6e3df',blend)
 # Continuous beluga-like back tapering to the muscular caudal peduncle.
 loft(skin,[(-132,-4,0,22,20),(-108,0,0,34,29),(-58,3,0,54,49),(-5,7,0,71,62),(72,4,0,81,77),(138,0,0,69,68),(171,-12,0,52,53),(192,-15,0,30,35),(201,-10,0,2,3)],0,27,32,'water')
 for d,side in [(-1,'L'),(1,'R')]:
  joint('world')
  eye([111,0,d*72],9,[.2,.08,d])
  sweep('113b5f',[[115,-17,d*71],[157,-24,d*57],[188,-23,d*41],[199,-24,d*5]],[1.4,2,1.6,.7],6,steps=12)
  for i in range(10):
   x=68-i*13
   gem('63c4cf',[x,30+11*sin(i*.61),d*(69-.19*i*i-4*sin(i*.61))],2.5+(i%3)*.75,n=6)
  joint("Fin"+side,[8,-18,56*d])
  # Curved pectoral fins, slightly rolled over the trailing edge.
  loft('267695',[(-95,-52,122*d,.4,.4),(-77,-49,111*d,7,9),(-31,-38,97*d,16,24),(0,-24,73*d,20,21),(22,-22,61*d,15,12),(32,-19,57*d,.5,.5)],0,13,14,'water')
 joint("TailStock",[-105,0,0])
 gem('20668a',[-111,-2,0],[29,32,28],n=18,finish='water')
 loft('185679',[(-218,32,0,9,14),(-179,12,0,16,18),(-144,-3,0,23,20),(-113,0,0,30,26),(-96,0,0,24,21)],0,14,17,'water')
 joint("Flukes",[-202,26,0],"TailStock")
 for d in [-1,1]:
  loft('185e84',[(-273,47,d*84,.4,.5),(-258,40,d*69,6,20),(-241,33,d*44,9,37),(-222,30,d*29,11,33),(-202,24,d*15,12,21),(-193,23,0,7,12)],0,13,16,'water')
 joint("Jet",[55,79,0])
 for i in range(7):
  d=np.array([sin(i*2.4),0.,cos(i*2.4)])
  p=np.array([55.,79.,0.])
  sweep('93e8fa',[p,p+[0,22,0],p+d*14+[0,54,0],p+d*(38+5*i)+[0,68-i*2,0],p+d*(52+4*i)+[0,49-i*3,0]],[4,3.5,2,1.4,.35],7,'water',11)
  gem('c3f7ff',p+d*(58+4*i)+[0,42-i*3,0],4,n=8,finish='water')


def autumn():
 joint('world')
 loft('864321',[(-126,-16,0,6,9),(-106,-5,0,44,49),(-50,0,0,62,73),(13,0,0,56,71),(63,0,0,32,41)],1,17,22)
 gem('ecb87c',[0,-38,31],[60,77,32],n=22)
 for row in range(4):
  for j in range(-2,3):
   p=np.array([j*19,-15-row*18-3*(j%2),63-.88*row*row-1.52*j*j])
   feather(['c88d51','a25931','da9d57'][(j+row)%3],p+[j*3,-17,-1],p,5,n=5)
 for d in [-1,1]:
  for j in range(3):gem('ce7d35',[d*(19+j*8),-109,27],[5,9,12],rx(.72),n=8)
 joint("Fan",[0,-72,-17])
 for i in range(-3,4):
  feather(['7e3e25','643125'][i%2],[i*15,-170+abs(i)*4,-52],[i*7,-64,-13],14)
 joint("OwlHead",[0,46,0])
 gem('934722',[0,64,2],[95,75,72],n=28)
 for d,side in [(-1,'L'),(1,'R')]:
  joint('OwlHead')
  for i in range(3):feather(['a26231','794127','8a481d'][i],[d*(77+5*i),151+7*i,3],[d*(38+8*i),87,28],21)
  gem('502822',[d*38,60,48],[53,55,31],rz(-d*.12),n=22)
  gem('f1c68f',[d*38,60,53],[49,51,31],rz(-d*.12),n=22)
  for i in range(9):
   a=i*.28-1.1
   p=np.array([d*38,60,76])
   feather('f4d2a1',p+[d*47*sin(a),47*cos(a),-9],p+[d*24*sin(a),24*cos(a),0],9,n=5)
  # Amber iris, lacquer pupil and reflected catch light move with the head.
  joint('Eye'+side,[d*38,63,80],'OwlHead')
  gem(dark,[d*38,63,80],[34,34,11],n=22)
  gem('ff921c',[d*38,63,85],[29,29,10],n=20,finish='lacquer')
  gem('17101f',[d*37,64,91],[21,22,9],n=18,finish='lacquer')
  gem('ffedb2',[d*37-7,73,99],5,n=10,finish='spark')
  gem('f7e1c5',[d*37+6,55,99],2,n=6)
 joint('OwlHead')
 sweep('e08614',[[0,58,77],[0,51,92],[0,42,99],[0,27,96]],[10,11,8,.6],10,steps=9)
 for d,side in [(-1,'L'),(1,'R')]:
  joint('Arm'+side,[d*53,7,-12])
  gem('914124',[d*91,1,-15],[59,35,22],rz(.18*d),n=18)
  for i in range(9):
   x=d*(60+i*9)
   c=['7c341e','a85124','a7622e'][i%3]
   feather(c,[x+d*(16+i*2),-61+i*4,-13],[x,24,-9],15,sweepback=-17*d)
  joint('Primaries'+side,[d*132,11,-13],'Arm'+side)
  for j in range(9):
   # Outer primaries are longer and splay during the power stroke.
   start=[d*(121+j*2),18-3*j,-15+1.1*j]
   tip=[d*(256-j*8),38-13*j+.53*j*j,-21+j]
   feather(['763621','894921','5c2e24'][j%3],tip,start,15,-25*d,.06*d)
   mid=np.array(start)*.33+np.array(tip)*.67
   feather('d7a55b',mid+[d*9,-4,5],mid-[d*7,-1,-5],6,n=5)
   feather(['ce8034','ad5821'][j%2],[d*(196-6*j),26-9*j,1],[d*117,12-2*j,0],13,-17*d)
  joint('Arm'+side)
  for i in range(7):
   x=d*(54+10*i)
   feather(['e49c41','c06d25'][i%2],[x+d*27,-24+i*4,9],[x,23,1],15,sweepback=10*d)

def build(g):
 for name,fn in [('sleigh',winter),('silk',spring),('whale',summer),('owl',autumn)]:
  fn()
  store(name,g)

