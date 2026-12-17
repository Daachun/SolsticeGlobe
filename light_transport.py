"""Radiometric textures for the frosted panes and actual lantern facets."""
import numpy as np
from scipy.ndimage import gaussian_filter
from functools import lru_cache
from PIL import Image
from sculpt import unit
from math import pi,sin,cos

FLOOR = ['e2f6ff','92c553','599643','bd6527']
WINDOW,ROUND = 'f0b275','ffc983'

def panes(at):
 a=np.pi/8
 def point(i,j):
  theta=(i+.5*(j%2))*a
  r=[.034,.046,.046,.037][j]
  return at@np.array([r*sin(theta),-.044+.03*j,r*cos(theta)])
 for i in range(16):
  for j in range(3):
   p=np.array([point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)])
   for tri in [[0,1,2],[0,2,3]]:
    face=p[tri]
    n=unit(np.cross(face[1]-face[0],face[2]-face[0]))
    yield face,n,(i+j)%3

def refract(incident,normal,ratio):
 cosi=np.sum(incident*normal,-1,keepdims=True)
 k=1.-ratio**2*(1.-cosi**2)
 out=incident*ratio+(np.sqrt(np.maximum(k,0))-ratio*cosi)*normal
 return out,(k.ravel()>0)&(cosi.ravel()>0)

@lru_cache(None)
def caustic():
 # Uniform barycentric samples on the exact mesh. A smooth interior sleeve
 # and the cut exterior bend the rays in sequence. Discard total reflection.
 size=1024
 rgb=np.zeros((size,size,3))
 rng=np.random.default_rng(3018)
 from scipy.stats import qmc
 samples=qmc.Sobol(2,scramble=True,seed=3018).random_base2(12)
 samples[samples.sum(1)>1]=1-samples[samples.sum(1)>1]
 for s in [-1,1]:
  t=.354*s
  A=np.array([[cos(t),0,sin(t)],[0,1,0],[-sin(t),0,cos(t)]])
  center=A@[0,.266,.723]
  for tri,n,_ in panes(A):
   if tri[:,1].min()>=0:continue
   rays=tri[0]+samples@(tri[1:]-tri[0])
   norm=unit(rays*[1,0,1])
   start=center+rays
   area=np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
   irradiance=area*np.maximum(0,unit(rays)@n)/np.sum(rays*rays,axis=1)
   for channel,ior in enumerate((1.496,1.516,1.55)):
    inside,valid=refract(unit(rays),norm,1/ior)
    d,ok=refract(inside,n,ior)
    # Exact positive ray/terrain intersection in ellipsoid space.
    x=start/[.837,.068,.837];q=d/[.837,.068,.837]
    a=np.sum(q*q,1);b=np.sum(x*q,1);c=np.sum(x*x,1)-1
    det=b*b-a*c
    dist=(-b-np.sqrt(np.maximum(0,det)))/a
    hits=start+d*dist[:,None]
    mask=valid&ok&(det>=0)&(dist>0)&(hits[:,1]>0)&(hits[:,2]<.752)
    pixel=np.rint((hits[mask][:,[0,2]]/1.674+.5)*(size-1)).astype(int)
    distance=np.linalg.norm(hits[:,[0,2]]-center[[0,2]],axis=1)
    footprint=np.clip((.465-distance)*5,0,1)**2*np.clip((distance-.07)*18,0.,1.)
    np.add.at(rgb[:,:,channel],(pixel[:,1],pixel[:,0]),irradiance[mask]*footprint[mask])
 rgb=gaussian_filter(rgb,(2.55,2.55,0))
 # Shoulder on hot caustics and soft scattering into the snow.
 rgb=.84*(1-np.exp(-rgb*1.85))+.16*(1-np.exp(-gaussian_filter(rgb,(8.,8.,0))*4))
 return Image.fromarray(np.uint8(np.clip(rgb,0,1)**(1/2.2)*255))

@lru_cache(None)
def room(roundpane):
 # Frosted illumination through blown glass, with timber edge occlusion.
 y,x=np.mgrid[0:384,0:384]/383
 y=1-y
 u=x-.5;v=y-.5;r=np.hypot(u,v)
 if roundpane:
  L=.25+.54*np.exp(-7*(u*u+(v+.07)**2))
  L*=.41+.59*np.clip((.5-r)*14,0,1)
  L*=1-.32*np.exp(-((r-.369)/.012)**2)
  az=np.arctan2(v,u)
  L*=1-.4*np.clip((np.abs(np.cos(az*6))-.988)*125,0,1)*np.clip((r-.37)*35,0,1)
  L+=.18*np.exp(-85*((u-.12)**2+(v+.09)**2))
 else:
  # Woven side curtains, two lamps at different depths and a darker transom.
  gather=.077+.35*(y-.405)**2
  shadow=np.clip((gather-np.minimum(x,1-x)+.04)*13,0,1)
  L=.27+.28*(1-y)+.3*np.cos(u*3.4)
  L*=1-shadow*(.61+.23*np.cos(111*x+5*np.cos(y*6.2)))
  L*=.44+.56*np.clip(np.minimum(np.minimum(x,1-x),np.minimum(y,1-y))*12,0,1)
  L*=1-.4*np.exp(-((y-.18)/.017)**2)
  for px,py,radius in [(.33,.37,100),(.64,.68,180),(.56,.31,60)]:
   L+=.48*np.exp(-radius*((x-px)**2+(y-py)**2))
  L*=1-.37*np.exp(-((x-.48)/.04)**2)
 ripple=.017*np.sin(69*x+np.sin(y*51))+.012*np.cos(153*y+6*np.sin(x*18))
 L=np.clip(L+ripple,0.,1.)
 col=np.stack([L,L**1.68,.65*L**2.5],axis=-1)
 return Image.fromarray(np.uint8(col**(1/2.2)*255))

def finish(m,c,mat,uv,tiles):
 if c in FLOOR:
  x,y,z=m.vertices.T
  uv=np.c_[x/1.674+.5,.5-z/1.674]
  mat.emissiveTexture=caustic()
  mat.emissiveFactor=[.65,.46,.34]
  mat.baseColorTexture,mat.normalTexture,mat.metallicRoughnessTexture=tiles('powder' if c==FLOOR[0] else 'meadow')
 elif c in (WINDOW,ROUND):
  # Reconstruct local UVs on the four elevations before the cabin's -0.31 yaw.
  x,y,z=(m.vertices-[.075,.035,-.13]).T
  x,z=x*cos(.31)+z*sin(.31),-x*sin(.31)+z*cos(.31)
  if c==WINDOW:
   local=np.where(abs(x)>.321,z,x-np.sign(x)*.219)
   uv=np.c_[.5+local/.133,.5+(y-.195)/.164]
  else:
   uv=np.c_[.5+x/.148,.5+(y-.493)/.148]
  mat.emissiveTexture=room(c==ROUND)
  mat.baseColorTexture=room(c==ROUND)
  mat.emissiveFactor=[1.,.65,.31]
  mat.roughnessFactor=.18
  uv=np.clip(uv,.002,.998)
 return uv

