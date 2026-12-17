"""Botanical geometry in Y-up coordinates."""
import sculpt
from math import pi,sin,cos
import random
import numpy as np

def configure(ctx):
 globals().update({k:ctx[k] for k in ('put','ball','rod','ry','rz','glow','star','gold','economy','brass','hot','red','snow','oak','pine','ring')})

def pitch(t):
 return np.array([[1,0,0],[0,cos(t),-sin(t)],[0,sin(t),cos(t)]])

def fir(x,z,h,festive,winter):
 rng=random.Random(round((x+1)*1001))
 U=rng.uniform
 palette=['0d352d','1d593b','216140','337649','124435']
 root=np.array([x,0,z])
 put(sculpt.sweep([[0,0,0],[0,h*.28,0],[0,h*.7,0],[0,h,0]],[.044,.036,.019,.003],16),oak,root,1)
 # A spiral phyllotaxis keeps silhouettes from lining up into horizontal bands.
 count=(28 if h>.55 else 19) if economy else (61 if h>.55 else 38)
 for i in range(count):
  t=i/(count-1)
  a=i*2.399963+U(-.11,.11)
  y=h*(.255+.704*t)
  L=h*(.295*(1-t)**.84+.032)*U(.86,1.09)
  slope=.40-.49*t+U(-.09,.09)
  A=ry(a)@pitch(slope)
  p=root+[0,y,0]
  rod(pine,p,p+A@[0,0,L],.009*h,6)
  sprays=3 if economy else (7 if h>.55 else 5)
  for k in range(sprays):
   u=(k+.5)/(sprays+.5)
   q=p+A@[0,0,L*u]
   for sign in [-1,1]:
    B=A@ry(sign*(.95-.42*u+U(-.18,.18)))@pitch(U(-.22,.28))
    length=L*(.55-.30*u)
    put(sculpt.blade,rng.choice(palette),q,[(.41 if economy else .23)*length,.19*length,length],B)
    for j in range(0 if economy else (1 if winter else 2)):
     C=B@ry(.51*(-1)**j)@pitch(U(-.39,.46))
     put(sculpt.blade,rng.choice(palette),q+B@[0,0,(.18+j*.29)*length],[length*.055,length*.05,length*(.58-.07*j)],C)
  if winter and i%5!=1:
   put(sculpt.snowbranch(L*.99,L*.254,min(.037*h,.155*L),a,economy),snow,p+A@[0,.029*h,L*.05],1,A)
  if festive and i%4==0 and t<.91:
   q=p+A@[0,-.009,L*1.026]
   ball(red if i%3 else gold,q,.024,N=22)
   rod(gold,q+[0,.02,0],q+[0,.031,0],.007)
 if festive:
  center=np.array([x,h*1.038,z])
  put(sculpt.bulb_star(),gold,center,.097)
  for side in (-1,1):
   for i in range(5):
    A=rz(i*2*pi/5)
    ball(hot,center+A@[0,.047,.022*side],[.005,.019,.004],A,10)
   ball(hot,center+[0,0,.029*side],.013,N=14)
  old=None
  for i in range(134):
   u=i/133;a=26.9*u
   q=ry(a)@[0,h*(.148+.771*u+.015*sin(6*a)),h*(.329-.272*u)]+root
   if old is not None:rod(gold,old,q,.0026,6)
   old=q
   if i%3==0:glow(q,.0105)
   else:ball(gold,q,.007,N=8)

def tree(x,z,h,s):
 rng=random.Random(647)
 U=rng.uniform
 palette=[None,['ffadc1','ffdee8','f8759a','ca4572'],['2f6a35','72ab25','9cb832','34773b'],['b53312','fa650d','ffa414','dc4517']][s]
 root=np.array([x,0,z])
 put(sculpt.sweep([[0,0,0],[.018,.26,0],[-.016,.48,0],[.04,.64,0],[0,.86,0]],[.065,.042,.03,.021,.008],22),oak,root,1)
 for i in range(15):
  t=i/14
  A=ry(2.39996*i)
  p=root+[0,.26+t*.43,0]
  length=.17-.085*t
  q=p+A@[0,.205,length]
  put(sculpt.sweep([[0,0,0],[0,.064,length*.63],[0,.205,length]],[.021,.014,.004],9),oak,p,1,A)
  for j in range(0,8,2 if economy else 1):
   B=ry(j*2.4+i)
   tip=q+B@[0,U(.027,.16),U(.048,.126)]
   rod(oak,q,tip,.004,6)
   for k in range(7 if economy else 16):
    C=ry(k*2.399+j)@pitch(U(-1.38,.94))@rz(U(-1.2,1.2))
    w=U(.018,.034)*(1.42 if economy else 1)
    put(sculpt.broadleaf(economy),rng.choice(palette),tip+C@[0,0,U(-.025,.039)],[w,w*.67,w*2.31],C)
   if s==1:
    for m in range(1 if economy else 2):
     C=ry(m*2.4+i)@pitch(U(-1,1))
     center=tip+C@[0,0,.061]
     for k in range(5):
      R=C@rz(k*1.2566)
      put(sculpt.petal(7 if economy else 12),rng.choice(palette[:2]),center+R@[.014,0,0],[.015,.010,.006],R)
     ball(hot,center,.005,N=8)
   if s==2 and j==2:ball(red,tip+[0,-.047,0],.023,N=18)

