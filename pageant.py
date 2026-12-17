"""Miniature visitors and layered landscapes for the four seasonal shows."""
import numpy as np
from math import sin,cos,pi,sqrt
import random
import sculpt

def build(g):
 globals().update({k:g[k] for k in ('put','save','rod','ball','box','star','ring','ry','rz','X','I','gold','brass','red','ink','ice','hot','lamp','pine','snow','cream','oak')})
 import puppets
 puppets.build(g)
 parcel()
 import vista
 vista.make(g)
 optics()
 cloud()

def parcel():
 box(red,[0,0,0],[.083,.078,.078])
 box(gold,[0,0,0],[.013,.081,.081])
 box(gold,[0,0,0],[.085,.011,.081])
 for k in [-1,1]:ring(gold,[k*.014,.048,0],.014,.004,I)
 save('parcel')

def optics():
 # Cut glass lantern covers. Each lozenge gets its own plane normal.
 for sign in [-1,1]:
  A=ry(sign*.354)
  center=A@[0,.266,.723]
  from light_transport import panes
  for p,n,k in panes(A):
   put((p,np.array([[0,1,2]]),np.tile(n,(3,1))),['c1ecff','f9e6be','e2c3ff'][k],center,1)
 # Bevelled stained-glass window diamonds on the cottage facade.
 A=ry(-.31)
 for k in [-1,1]:
  for i in [-1,1]:
   for j in [-1,1]:
    center=A@[.219*k+.034*i,.195+.04*j,.307]+[.075,.035,-.13]
    for m in range(4):
     B=A@rz(m*pi/2)
     p=np.array([B@[-.024,-.024,0],B@[.024,-.024,0],B@[0,0,.009]])
     n=sculpt.unit(np.cross(p[1]-p[0],p[2]-p[0]))
     put((p,np.array([[0,1,2]]),np.tile(n,(3,1))),['c1ecff','f9e6be','e2c3ff'][m%3],center,1)
 save('prism')

def cloud():
 # Soft density slice. The runtime distributes instances in three dimensions.
 a,r=np.meshgrid(np.linspace(0,2*pi,19)[:-1],np.linspace(.0001,1,10))
 x=r*np.cos(a);y=r*np.sin(a)
 v=np.stack([x,y,x*0],2).reshape(-1,3)
 i=np.arange(len(v)-18);j=i+1-(i%18==17)*18
 f=np.vstack([np.c_[i,i+18,j],np.c_[j,i+18,j+18]])
 put((v,f,np.tile([0.,0.,1.],(len(v),1))),'d8edfa',[0,0,0],1)
 save('vapour')
