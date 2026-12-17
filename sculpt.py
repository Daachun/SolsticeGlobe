"""Parametric surface tools. Mesh data is in the local space of each object."""
import numpy as np, trimesh as tr, sys
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).parent/'.tools'))
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
pi=np.pi

def unit(v):
 return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)

@lru_cache(None)
def rounded(ext,fillet,n=3):
 half=np.array(ext)/2
 radius=min(min(half)*.87,fillet)
 core=half-radius
 vs=[];ns=[];fs=[]
 for k in range(3):
  u=(k+1)%3;v=(k+2)%3
  for sign in [-1,1]:
   def knots(i):
    a=core[i]+radius*np.linspace(0,1,n+1)
    return np.r_[-a[::-1],a]
   U,V=np.meshgrid(knots(u),knots(v))
   p=np.empty((U.size,3))
   p[:,k]=sign*half[k];p[:,u]=U.ravel();p[:,v]=V.ravel()
   q=np.clip(p,-core,core)
   normal=unit(p-q)
   vs.append(q+radius*normal);ns.append(normal)
   s=U.shape[1];i=np.arange(U.size).reshape(U.shape)[:-1,:-1].ravel()
   f=np.vstack([np.c_[i,i+1,i+s],np.c_[i+s,i+1,i+s+1]])+(len(vs)-1)*len(p)
   fs.append(f[:,::sign])
 return np.vstack(vs),np.vstack(fs),np.vstack(ns)

@lru_cache(None)
def sheet(rings,res):
 i=np.arange((rings-1)*res)
 j=i+1-(i%res==res-1)*res
 return np.vstack([np.c_[i,j,i+res],np.c_[j,j+res,i+res]])

def sweep(points,radii,count=8):
 p=np.asarray(points)
 tang=unit(np.gradient(p,axis=0))
 guide=np.eye(3)[np.argmin(np.abs(tang.mean(0)))]
 x=unit(np.cross(tang,guide))
 z=unit(np.cross(tang,x))
 theta=np.arange(count)[None,:,None]*2*pi/count
 normal=x[:,None,:]*np.cos(theta)+z[:,None,:]*np.sin(theta)
 v=p[:,None,:]+normal*np.asarray(radii)[:,None,None]
 return v.reshape(-1,3),sheet(len(p),count),normal.reshape(-1,3)

@lru_cache(None)
def roof_cap(economy=False):
 # A single watertight implicit snow surface bridges both slopes, rolls over
 # the eaves and sags unevenly. Distances are measured perpendicular to pitch.
 step=.026 if economy else .0135
 x,y,z=np.mgrid[-.535:.536:step,.24:.94:step,-.45:.451:step].astype('f')
 u=np.sqrt(x*x+.00135)
 slope=(y+u-.825)*.707107
 eave=(u-y-.105)*.707107
 ripple=.009*np.sin(26*x+8*z)*np.cos(29*z-5*x)+.005*np.sin(58*z+9*x)
 ridge=.021*np.exp(-95*x*x)
 sag=.017*np.sin(38*z+13*x)+.009*np.cos(72*z)
 d1=np.abs(slope-ridge-ripple)-.039
 d2=eave+sag
 d3=np.abs(z)-.373+.008*np.sin(42*x+2*z)
 d=np.sqrt(sum(np.maximum(d+.026,0)**2 for d in [d1,d2,d3]))-.026
 v,f,normal,_=marching_cubes(gaussian_filter(d,.7),0,gradient_direction='ascent')
 v=v*step+[-.535,.24,-.45]
 m=tr.Trimesh(v,f,process=False)
 if m.volume<0:m.invert()
 return m.vertices.view(np.ndarray),m.faces.view(np.ndarray),m.vertex_normals.view(np.ndarray)

def leaf():
 # folded lanceolate leaf with a raised vein, the material shades both sides
 v=np.array([[0,0,0],[-.72,.24,.31],[0,.48,.31],[.72,.24,.31],[-1,.42,.58],[0,.63,.58],[1,.42,.58],[0,.79,1.]])
 f=np.array([[0,1,2],[0,2,3],[1,4,5],[1,5,2],[2,5,6],[2,6,3],[4,7,5],[5,7,6]])
 m=tr.Trimesh(v,f,process=False)
 n=m.vertex_normals
 return v,f,n
blade=leaf()

def snowbranch(length,width,depth,phase,economy=False):
 rows,cols=(6,5) if economy else (9,8)
 t=np.linspace(0,1,rows)[:,None]
 a=np.linspace(0,2*pi,cols+1)[None,:-1]
 r=(np.sin(pi*t)**.44)*(1-.42*t)+.002
 w=width*r*(1+.105*np.sin(4*a+phase+14*t)+.081*np.sin(21*t+phase))
 x=w*np.cos(a)
 y=depth*r*np.sin(a)*(1+.16*np.cos(13*t+phase))+.049*length*np.sin(6*t)
 z=np.broadcast_to(t*length,x.shape)
 v=np.stack([x,y,z],2).reshape(-1,3)
 f=sheet(rows,cols)
 m=tr.Trimesh(v,f,process=False)
 return v,f,m.vertex_normals.view(np.ndarray)

@lru_cache(None)
def broadleaf(economy=False):
 # Smooth longitudinal roll with raised veins, curled tip and softly serrated edges.
 t,v=np.meshgrid(np.linspace(0,1,3 if economy else 5),np.linspace(-1,1,3),indexing='ij')
 w=(.003+np.sin(np.pi*t)**.85)*(1+.07*np.cos(21*t))
 xyz=np.stack([v*w,.68*np.sin(2.35*t)-v*v*w*.31+.14*v*t*t,t],2).reshape(-1,3)
 j=np.arange(t.size).reshape(t.shape)[:-1,:-1].ravel()
 f=np.vstack([np.c_[j,j+3,j+1],np.c_[j+1,j+3,j+4]])
 n=tr.Trimesh(xyz,f,process=False).vertex_normals.view(np.ndarray)
 return xyz,f,n


@lru_cache(None)
def chamfer(ext,fillet):
 # A convex rounded box needs 6 flats, 12 bevels and 8 corners. Generate
 # one support vertex per axis at each corner and preserve the tangency normals.
 from itertools import product
 h=np.array(ext)*.5
 r=min(fillet,min(h)*.78)
 v=[]; n=[]
 for sign in np.array(list(product([-1,1],repeat=3))):
  for ax in range(3):
   normal=np.eye(3)[ax]*sign
   n.append(normal);v.append(sign*(h-r)+normal*r)
 v=np.array(v)
 from scipy.spatial import ConvexHull
 hull=ConvexHull(v)
 f=hull.simplices.copy()
 a,b,c=v[f].transpose(1,0,2)
 wrong=(np.cross(b-a,c-a)*a).sum(1)<0
 f[wrong]=f[wrong,::-1]
 return v,f,np.array(n)

def bulb_star():
 # Crisp five-point folded metal star, bevelled on both faces.
 a=np.arange(10)*np.pi/5
 r=np.where(np.arange(10)%2,.48,1.)
 p=np.c_[np.sin(a)*r,np.cos(a)*r,np.zeros_like(a)]
 v=np.vstack([p,p*.86+[0,0,.13],p*.86-[0,0,.13],[[0,0,.32],[0,0,-.32]]])
 i=np.arange(10); j=(i+1)%10
 f=np.vstack([np.c_[i,i+10,j],np.c_[j,i+10,j+10],np.c_[j+10,i+10,i*0+30],
              np.c_[i,j,i+20],np.c_[j,j+20,i+20],np.c_[i+20,j+20,i*0+31]])
 m=tr.Trimesh(v,f,process=False)
 if m.volume<0:m.invert()
 m.unmerge_vertices()
 return m.vertices,m.faces,m.vertex_normals


@lru_cache(None)
def petal(n):
 # Smoothly cupped flower petal with a shallow notch at the tip.
 t=np.arange(n)*2*pi/n
 v=np.c_[np.cos(t),np.sin(t)*(.88+.18*np.cos(t)),.29+.37*np.cos(t)**2]
 v[0,0]=.896
 v=np.vstack([v,[[0.,0.,-.56]]])
 f=np.c_[np.arange(n),(np.arange(n)+1)%n,np.full(n,n)]
 normals=unit(np.c_[-.35*v[:,0],-.7*v[:,1],np.ones(n+1)])
 return v,f,normals
