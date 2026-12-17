"""Distant sky, successive landforms and near details behind one real portal."""
import numpy as np
from math import sin,cos,pi
import random

def make(g):
 put,save,ball,rod,ring,rz,I,hot,lamp=(g[k] for k in ('put','save','ball','rod','ring','rz','I','hot','lamp'))
 # Actual aperture geometry. The opaque world extends past the circle on all sides.
 a=np.arange(96)*2*pi/96
 v=np.vstack([np.zeros(3),np.c_[.202*np.cos(a),.202*np.sin(a),np.zeros(96)]])
 i=np.arange(96)
 put((v,np.c_[i*0,i+1,(i+1)%96+1],np.tile([0.,0.,1.],(len(v),1))),'000011',[0,0,0],1)
 save('oculus')
 rng=random.Random(1853)
 for idx,name in enumerate(('dawn','lagoon','harvest')):
  # Z is the actual optical depth, independent of the radius of the iris.
  # The gradient and sun are far behind the foreground. They have binocular parallax.
  palette=[['f8abd3','ba78aa','845689','4a396e','2b3154','ffe2da'],
           ['feeaab','82cfeb','3b98bd','186694','0c4068','fff9ca'],
           ['ffa14a','d44e35','913347','522442','241c3c','ffeca3']][idx]
  def ridge(x,top,bottom,z,c):
   v=np.vstack([np.c_[x,x*0+bottom,x*0+z],np.c_[x,top,x*0+z]])
   n=len(x);i=np.arange(n-1)
   f=np.vstack([np.c_[i,i+1,i+n],np.c_[i+1,i+n+1,i+n]])
   put((v,f,np.tile([0.,0.,1.],(len(v),1))),c,[0,0,0],1)
  # Exaggerated panorama exceeds the portal so oblique viewing reveals new land.
  x=np.linspace(-.89,.89,161)
  ridge(x,x*0+.81,-.86,-.51,'effeff')
  sunx=[.072,-.072,.041][idx]
  ball(palette[5],[sunx,.077,-.438],[.066,.066,.018],N=32)
  for i in range(70):
   p=[rng.uniform(-.49,.49),rng.uniform(.044,.244),-.413]
   ball('fff5ce',p,rng.uniform(.00075,.0025),N=6)
  for i in range(8):
   cx=(i-3.5)*.091
   cy=.106+.061*sin(i*4.17)
   for j in range(5):
    ball(palette[5],[cx+j*.021,cy+.007*sin(j*1.24),-.292+i*.004],[.029,.009+.009*sin(j*pi/4),.012],N=12)
  for k in range(4):
   top=.013*np.sin(30*x+k)+.007*np.sin(74*x+k*3)+.004*np.sin(215*x+k*5)
   top+=.038*np.cos(17*x+2.42*k)-.044*k+.015
   if idx==1:
    if k<2:top=top*.55-.029
    else:top=-.056-.038*(k-2)+.004*np.cos(x*71+3*k)
   ridge(x,top,-.6,[-.349,-.244,-.154,-.073][k],palette[1+k])
  if idx==1:
   for i in range(48):
    y=rng.uniform(-.186,-.052)
    xx=rng.uniform(-.29,.29)
    ball(palette[5] if abs(xx-sunx)<.036 else '7ed7e9',[xx,y,-.048],[rng.uniform(.004,.025),.0016,.001],N=6)
   # Tiny distant sailboats on the horizon.
   for x0,y0 in [(.086,-.034),(-.16,-.042)]:
    ball('543544',[x0,y0,-.103],[.022,.003,.003],N=10)
    rod('543544',[x0,y0,-.105],[x0,y0+.055,-.105],.0013,5)
    for sign in (-1,1):
     pts=np.array([[x0,y0+.009,-.104],[x0+sign*.018,y0+.009,-.104],[x0,y0+.051,-.104]])
     put((pts,np.array([[0,1,2],[2,1,0]]),np.tile([0,0,1.],(3,1))),palette[5],[0,0,0],1)
  else:
   for i in range(24):
    x0=rng.uniform(-.31,.31)
    y0=-.14+.045*sin(x0*23)
    h=rng.uniform(.019,.075)
    for k in range(3):
     width=h*(.26-.045*k)
     xx=x0+np.array([-width,0,width])
     yy=y0+k*h*.24+np.array([0,h*.58,0])
     ridge(xx,yy,y0+k*h*.24,-.05-.0001*i,palette[4])
  save(name)

 ring(hot,[0,0,.003],.203,.0038,I,104)
 ring(lamp,[0,0,.007],.211,.0017,I,104)
 for i in range(121):
  R=rz(i*pi*2/121)
  p=R@[0,.199+rng.uniform(-.008,.012),.008]
  rod(hot if i%3 else lamp,p,p+R@[rng.uniform(.009,.039),rng.uniform(.001,.026),.002],rng.uniform(.0006,.002),5)
  ball(lamp,p+R@[.041,.019,0],.0028,N=6)
 save('vortex')

