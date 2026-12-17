"""Solstice • miniature foundry. Local Y up, +Z towards observer, units = globe radius."""
from compact import compact
import sculpt, finishes, arbor, light_transport as optics
import numpy as np, trimesh as tr, random, json, sys
from pathlib import Path
from math import sin,cos,pi,sqrt,atan2
from collections import defaultdict
from functools import lru_cache
out=Path('app/src/main/assets')
(out/'assets').mkdir(exist_ok=True)
nodes=[]
economy=False
parts=defaultdict(list)
I=np.eye(3)
def rz(a):return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def ry(a):return np.array([[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]])
X=tr.transformations.rotation_matrix(pi/2,[1,0,0])[:3,:3]
group=I
offset=np.zeros(3)
def put(m,c,p,s,R=I):
 v,f,n=m
 A=group@R
 parts[c].append(((v*s)@A.T+group@p+offset,f,tr.unitize((n/s)@A.T)))
@lru_cache(None)
def sphere(N):
 a,b=np.meshgrid(np.arange(N)*2*pi/N,np.linspace(-pi/2,pi/2,N//2+1))
 v=np.stack([np.cos(a)*np.cos(b),np.sin(b),np.sin(a)*np.cos(b)],2).reshape(-1,3)
 j=np.arange(len(v)-N); k=j+1-(j%N==N-1)*N
 f=np.vstack([np.c_[j[N:],j[N:]+N,k[N:]],np.c_[k[:-N],j[:-N]+N,k[:-N]+N]])
 return v,f,v

def ball(c,p,s,R=I,N=16):
 # Angular tessellation follows the actual size of the object at table scale.
 r=np.max(s)
 budget=6 if r<.009 else 8 if r<.016 else 12 if r<.026 else 16 if r<.045 else 24 if r<.088 else 36 if r<.16 else 56 if r<.37 else 96
 if economy:budget=max(6,(budget//4)*2)
 put(sphere(min(N,budget)),c,p,s,R)
def raw(m):
 return m.vertices.view(np.ndarray),m.faces.view(np.ndarray),m.vertex_normals.view(np.ndarray)
cube=tr.creation.box()
cube.unmerge_vertices()
def box(c,p,s,R=I):
 d=min(s)
 if economy and (d<.025 or max(s)<.16):
  put(raw(cube),c,p,s,R)
 elif d<.06 or economy:
  put(sculpt.chamfer(tuple(s),min(.004,.21*d)),c,p,1,R)
 else:
  put(sculpt.rounded(tuple(s),min(.006,.2*d),2),c,p,1,R)
@lru_cache(None)
def cyl(n):
 m=tr.creation.cylinder(radius=1,height=1,sections=n)
 return raw(m)
def rod(c,p,q,r,n=12):
 d=np.subtract(q,p);h=np.linalg.norm(d)
 if economy:n=max(5,n//2)
 elif r<.006:n=min(n,7)
 put(cyl(n),c,np.add(p,q)*.5,[r,r,h],tr.geometry.align_vectors([0,0,1],d/h)[:3,:3])
@lru_cache(None)
def donut(r,t,n,m):return raw(tr.creation.torus(r,t,major_sections=n,minor_sections=m))
def ring(c,p,r,t,R=X,n=48):
 sides=min(n,144 if r>.25 else 56 if r>.11 else 32 if r>.035 else 18)
 section=9 if t>.013 else 6
 if economy:sides=max(10,sides//2);section=5
 put(donut(r,t,sides,section),c,p,1,R)
gold='d8a352';brass='92502c';ink='112837';pine='114336';red='ae182e';snow='e1f4ff';oak='53231c';cream='ffd499';lamp='ffb33f';hot='fff2bf';ice='86efff';glass='aff0ff';haze='ffac42'
two_sided=set('0d352d 1d593b 216140 337649 124435 286641 ffadc1 ffdee8 f8759a ca4572 2f6a35 72ab25 9cb832 34773b b53312 fa650d ffa414 dc4517 418732 317032 a64719 ff82be ffb00c ffbd36 ffddea ffcb24 ff8e22'.split())
def save(name,pos=(0,0,0),tap=False):
 print('Baking',name,flush=True)
 scene=tr.Scene()
 for c,chunks in parts.items():
  v,f,n=zip(*chunks)
  m=tr.Trimesh(np.vstack(v),np.vstack([a+i for a,i in zip(f,np.cumsum([0]+list(map(len,v))))]),vertex_normals=np.vstack(n),process=False)
  alpha={glass:12,haze:24}.get(c,255)
  mat=tr.visual.material.PBRMaterial(name='finish_'+c,baseColorFactor=[*bytes.fromhex(c),alpha],metallicFactor=.83 if c in (gold,brass,'b97a34') else .18 if c in (ink,red,glass) else 0.,roughnessFactor=.075 if c==glass else .24 if c in (red,ink,gold,brass) else .64,alphaMode='BLEND' if alpha<255 else 'OPAQUE',emissiveFactor={lamp:[1,.37,.035],hot:[1,.84,.48],ice:[.25,.8,1],haze:[1,.36,.04]}.get(c))
  if c in two_sided:mat.doubleSided=True
  uv=finishes.finish(m,c,mat)
  uv=optics.finish(m,c,mat,uv,finishes.maps)
  m.visual=tr.visual.TextureVisuals(uv=uv,material=mat)
  if c==haze:
   u=np.tile(np.repeat(np.linspace(0.,1.,14),24),len(v))
   l=.61*np.exp(-42*u*u)+.39*np.exp(-6*u*u)
   m.visual.vertex_attributes["color"]=np.round(np.stack([l,l,l,np.ones(len(l))],1)*255).astype("uint8")
  if name in ("dawn","lagoon","harvest") and c=="effeff":
   # Wide panoramic sky, observed only through PortalMaterial.
   y,x=np.mgrid[0:384,0:768];x=x/767*1.78-.89;y=.81-y/383*1.67
   top,horizon,glow,sx={
    "dawn":([41,16,115],[241,116,192],[255,231,153],.072),
    "lagoon":([5,61,147],[80,222,244],[255,237,175],-.072),
    "harvest":([39,14,82],[245,87,45],[255,202,83],.041)
   }[name]
   t=np.clip(.94-y*3.09,.0,1.)[...,None]
   g=np.exp(-20*(x-sx)**2-47*(y-.077)**2)[...,None]
   sky=np.array(top)*(1-t)+np.array(horizon)*t
   from PIL import Image
   mat.baseColorTexture=Image.fromarray(np.uint8(sky*(1-g)+np.array(glow)*g))
   mat.baseColorFactor=[255]*4
   m.visual.uv=np.c_[(m.vertices[:,0]+.89)/1.78,(m.vertices[:,1]+.86)/1.67]
  if name=="vapour":
   x,y,z=m.vertices.T
   noise=.11*np.sin(10*x+4*y)*np.cos(y*9)+.047*np.sin(x*25)*np.sin(y*24+x*6)+.026*np.cos(y*39+x*28)
   strength=np.clip(1.8-2.9*(x*x+y*y)+noise*2,0,1)**1.4
   l=np.clip(.83+.27*y+noise,.48,.993)
   m.visual.vertex_attributes["color"]=np.uint8(np.stack([l*.95,l,np.minimum(l+.09,1),strength],1)*255)
  scene.add_geometry(m,geom_name=name+c)
 from bake import occlude
 if name not in ("vapour","prism","crystal","mist","particles","dawn","lagoon","harvest","oculus"):occlude(scene,{glass,haze,hot,ice,lamp,"b6ddee","fde1a2",optics.WINDOW,optics.ROUND})
 if name.removeprefix('low_') in ('winter','spring','summer','autumn'):
  for mesh in scene.geometry.values():
   if mesh.visual.material.name.endswith("fde1a2"):continue
   p=mesh.vertices
   x,y,z=p.T
   # Baked spatial scalar field, shared across all surfaces in the same space.
   field=.1+.62*y+.13*x+.07*z+.057*np.sin(23*x+11*z)*np.sin(26*y)+.05*np.sin(66*z-40*y+13*x)+.033*np.sin(93*x+88*y-102*z)
   colors=mesh.visual.vertex_attributes.get('color',np.full((len(x),4),255,dtype=np.uint8))
   colors[:,3]=np.clip(255*(.88-field),9,245).astype('uint8')
   mesh.visual.vertex_attributes["color"]=colors
   mesh.visual.material.alphaMode="MASK"
   mesh.visual.material.alphaCutoff=.01
 path='assets/'+name+'.glb'
 (out/path).write_bytes(compact(tr.exchange.gltf.export_glb(scene,include_normals=True)))
 print(name,sum(len(m.faces) for m in scene.geometry.values()))
 nodes.append(dict(id=name,parent_id=None,selectable=tap,transform=dict(position=pos,rotation=[0,0,0,1],scale=[1]*3),mesh=dict(kind='glb',path=path)))
 parts.clear()
def disc(c,y,r,h):
 rod(c,[0,y-h/2,0],[0,y+h/2,0],r,128)
def star(p,r,c):
 for i in range(5):
  a=i*2*pi/5
  ball(c,np.add(p,rz(a)@[0,.38*r,0]),[r*.23,r*.64,r*.19],rz(a),12)
from dial import make_dial
make_dial(globals())
# A closed polished wall with an inward facing surface. No highlight meshes.
ball(glass,[0,.53,0],1,N=96)
v,f,n=sphere(88)
put((v,f[:,::-1],-n),'b6ddee',[0,.53,0],.982)
save('crystal')
# Density only for chimney smoke.
def smoke():
 p=np.zeros(3);r=1;A=I
 a,b=np.meshgrid(np.arange(24)*pi/12,np.linspace(.0001,1,14))
 v=np.stack([b*np.cos(a),b*np.sin(a),b*0],2).reshape(-1,3)
 j=np.arange(len(v)-24);k=j+1-(j%24==23)*24
 f=np.vstack([np.c_[j,j+24,k],np.c_[k,j+24,k+24]])
 put((v,f,np.tile([0.,0.,1.],(len(v),1))),haze,p,r,A)
def glow(p,r):
 # Small clear beads with a sliver of brass below the incandescent pin.
 ball(hot,p,.48*r,N=10)
 ball("fde1a2",p,.94*r,N=10)
 ball(gold,np.add(p,[0,-.58*r,0]),[r*.66,r*.22,r*.66],N=8)

def cabin(winter):
 global group,offset
 group=ry(-.31)
 offset=np.array([.075,.035,-.13])
 if winter:put(sculpt.roof_cap(economy),snow,[0,0,0],1)
 # clapboards
 for i in range(22):
  y=i*.031;w=min(.72,(.706-y)*1.94)
  box(['a4462c','93392c','b45132'][i%3],[0,y,0],[w,.030,.525])
 for j in [-1,1]:
  for k in [-1,1]:box(oak,[j*.343,.189,k*.26],[.051,.38,.049])
  box(oak,[0,.345,.27*j],[.745,.041,.04])
  R=rz(-j*pi/4)
  box(oak,[j*.219,.506,0],[.665,.075,.71],R)
  for row in ([] if winter else range(9)):
   for col in range(10):
    z=(col-4.5)*.071
    p=R@[j*(row-4)*.072,.057-.001*row,z]+[j*.219,.506,0]
    box(['29394c','384053'][(row+col)%2],p,[.086,.024,.069],R@rz(-j*.105))
  for k in [-1,1]:
   box('824228',[j*.218,.51,k*.36],[.68,.071,.029],R)
   box(gold,[j*.218,.487,k*.375],[.662,.005,.007],R)
  if winter:
   for i in range(17):
    z=-.33+i*.041
    length=.031+.058*(.5+.5*sin(i*5.31))
    put(sculpt.sweep([[0,.028,0],[.003,0,0],[.006,-length,0]],[.012,.009,.0007],12),'b9d9ed',[j*.45,.356,z],1)
  if winter:
   for i in range(12):
    p=[j*(.025+i*.038),.70-i*.038,.37]
    ball(pine,p,[.031,.028,.024],N=10)
    ball(red if i%2 else gold,np.add(p,[.008,.014,.018]),.012,N=8)
  for i in range(10):
   p=[j*(.026+i*.046),.683-i*.046,.414]
   glow(p,.013)
  # windows, four elevations
  for side in [0,1,2]:
   A=ry([0,pi,pi*j/2][side])
   def detail(c,p,s):
    box(c,A@np.add(p,[j*.219 if side!=2 else 0,.195,.27 if side!=2 else .363]),s,A)
   detail(oak,[0,0,0],[.171,.201,.037])
   detail(optics.WINDOW,[0,0,.022],[.133,.164,.012])
   detail(cream,[0,0,.031],[.009,.168,.01])
   for sideSign in [-1,1]:
    detail('a45a38',[sideSign*.083,0,.021],[.015,.191,.023])
    detail(gold,[sideSign*.075,0,.035],[.004,.182,.005])
    detail('824228',[0,sideSign*.093,.022],[.18,.014,.026])
   detail(oak,[0,0,.032],[.14,.01,.01])
   detail(snow if winter else cream,[0,-.094,.038],[.184,.019,.056])
 box(oak,[0,.137,.28],[.181,.293,.052])
 box(pine,[0,.134,.31],[.14,.265,.012])
 for i in range(5):box('235648',[(i-2)*.027,.133,.319],[.024,.245,.009])
 ball(gold,[.047,.118,.337],.011)
 for i in range(2):box('84645b',[0,.025-i*.022,.363+i*.05],[.233,.038,.078])
 ring(pine,[0,.197,.333],.044,.014,I)
 for i in range(29):
  A=rz(i*.21666)
  put(sculpt.blade,['286641',pine][i%2],A@[0,.042,0]+[0,.197,.347],[.008,.009,.021],A@ry(1.3))
 for i in range(8):ball(red,rz(i*pi/4)@[0,.043,0]+[0,.197,.35],.008,N=8)
 for j in [-1,1]:
  ring(gold,[0,.493,j*.278],.078,.013,I)
  ball(optics.ROUND,[0,.493,j*.278],[.074,.074,.009],N=48)
  for i in range(2):box(oak,[0,.493,j*.29],[.15,.012,.012],rz(i*pi/2))
 # chimney
 for i in range(10):
  for j in [-1,1]:
   R=ry(i*pi/2)
   box(['793431','9b4431','a65b4d'][(i+j)%3],R@[j*.031,.51+i*.04,0]+[.225,0,-.088],[.059,.038,.125],R)
 box(oak,[.225,.89,-.088],[.161,.053,.161])
 if winter:ring(snow,[.225,.922,-.088],.075,.024)
 group=I;offset=np.zeros(3)
arbor.configure(globals())
def fir(x,z,h,festive=False):arbor.fir(x,z,h,festive,winter)
tree=arbor.tree
smoke()
save('mist')
# Four distinct silhouettes share one GLB; the runtime references these meshes.
for i in range(6):
 A=rz(i*pi/3)
 rod('f1faff',[0,0,0],A@[0,.023,0],.0018,6)
 for j in [-1,1]:
  rod('f1faff',A@[0,.011,0],A@[j*.007,.018,0],.0014,6)
for j in [-1,1]:
 ball('fe84af',[j*.004,.003,0],[.007,.015,.002],rz(-j*.23),10)
ball('fff899',[0,0,0],.008,N=10)
for i in [-2,-1,0,1,2]:
 A=rz(i*.62)
 ball('f87b14',A@[0,.008,0],[.005,.014-.003*abs(i),.002],A,8)
rod('f87b14',[0,-.012,0],[0,0,0],.001,6)
save('particles')
import pageant
pageant.build(globals())
import typography
typography.build(out,nodes)


for stage in range(4):
 economy=stage>=4
 arbor.configure(globals())
 s=stage%4
 name=('low_' if economy else '')+['winter','spring','summer','autumn'][s]
 if len(sys.argv)>1 and name not in sys.argv[1:]:
  nodes.append(dict(id=name,parent_id=None,selectable=False,transform=dict(position=[0]*3,rotation=[0,0,0,1],scale=[1]*3),mesh=dict(kind="glb",path="assets/"+name+".glb")))
  continue
 random.seed(32)
 winter=s==0
 soil=[snow,'91c451','589541','bc6426'][s]
 disc(soil,-.024,.838,.055)
 v,f,n=sphere(48 if economy else 96)
 # Discard the buried lower hemisphere, preserving smooth boundary normals.
 use=np.min(v[f,1],axis=1)>=-1e-7
 idx,inv=np.unique(f[use],return_inverse=True)
 put((v[idx],inv.reshape(-1,3),n[idx]),optics.FLOOR[s],[0,0,0],[.837,.068,.837])
 cabin(winter)
 fir(.47,-.312,.84)
 fir(-.218,-.54,1.03)
 if winter:fir(-.464,.055,.965,True)
 else:tree(-.464,.055,.965,s)
 fir(.629,.072,.46)
 for i in range(8):
  z=.315+i*.061
  ball(['8597ab','cfa587','998273','c79977'][s],[.08*sin(i*.69)-.046,.068-i*.005,z],[.091,.012,.034],ry(.14*sin(i)))
 for i in range(50):
  a=random.uniform(0,2*pi);r=random.uniform(.52,.78)
  x,z=r*sin(a),r*cos(a)
  if abs(x)<.18:continue
  y=.059
  if winter:ball(snow,[x,.028,z],[.067,.046,.063],N=24)
  else:
   rod(pine,[x,.031,z],[x,y+.035,z],.004,6)
   for j in range(5):
    B=ry(j*1.257)
    put(sculpt.petal(7 if economy else 10),[snow,'ffddea','ffcb24','ff8e22'][s],B@[.013,y+.036,0]+[x,0,z],[.014,.011,.01],B@rz(.33)@X.T)
   ball(hot,[x,y+.043,z],.008,N=8)
 for j in [-1,1]:
  for i in range(6):
   A=ry(j*(.354+.214*i))
   box(oak,A@[0,.093,.723],[.037,.153,.037],A)
   ball(snow if winter else gold,A@[0,.171,.723],[.032,.019,.032])
   if i:
    for h in [.083,.134]:rod('bf7c4a',A@[0,h,.723],A@ry(-j*.214)@[0,h,.723],.012)
   if i==0:
    rod(ink,A@[0,.145,.723],A@[0,.222,.723],.014)
    rod(brass,A@[0,.221,.723],A@[0,.24,.723],.011)
    for h in (.226,.231,.236):ring(gold,A@[0,h,.723],.011,.0017)
    rod(brass,A@[0,.238,.723],A@[0,.259,.723],.003)
    # Opal capsule and brighter heart are deliberately much smaller than the glass.
    ball('dc691b',A@[0,.249,.723],[.007,.009,.007],N=12)
    ball(hot,A@[0,.266,.723],[.008,.0125,.008],N=18)
    ball('fde1a2',A@[0,.266,.723],[.016,.023,.016],N=16)
    # The filament sits inside a smooth secondary capsule.
    u=np.linspace(0,4*pi,29)
    coil=np.c_[.0093*np.sin(u),np.linspace(.255,.275,len(u)),.723+.0093*np.cos(u)]
    put(sculpt.sweep(coil,[.0013]*len(u),6),lamp,[0,0,0],1,A)
    for side in [-1,1]:
     pos=A@[side*.008,.265,.723]
     ball(lamp,pos,[.004,.011,.004],A@rz(side*.21),N=10)
     rod(brass,A@[side*.003,.237,.723],A@[side*.01,.26,.723],.0013)
    for side in [-1,1]:
     rod(brass,A@[side*.031,.22,.745],A@[side*.038,.313,.745],.004)
    ring(brass,A@[0,.225,.723],.034,.006)
    ring(brass,A@[0,.305,.723],.037,.006)
    ball(ink,A@[0,.318,.723],[.057,.021,.057])
    ball(gold,A@[0,.343,.723],.012)
 if winter:
  for i in range(3):
   box([red,pine,red][i],[-.44+.103*i,.107,.336],[.098,.104,.092])
   box(gold,[-.44+.103*i,.108,.336],[.014,.109,.095])
  for y,r in [(.121,.095),(.225,.069)]:ball(snow,[.417,y,.358],r,N=48)
  ring(red,[.417,.186,.358],.061,.016)
  for x in [.393,.441]:ball(ink,[x,.237,.421],.008)
  ball('ff6311',[.417,.22,.438],[.01,.01,.031])
  for y,r,h in [(.279,.084,.014),(.312,.054,.061)]:rod(ink,[.417,y,.358],[.417,y+h,.358],r,64)
  for i in range(3):ball(ink,[.417,.101+i*.033,.448],.009)
  for j in [-1,1]:
   rod(oak,[.417+j*.047,.15,.36],[.417+j*.139,.209,.36],.008)
   rod(oak,[.417+j*.115,.19,.36],[.417+j*.119,.228,.36],.006)
  ring(red,[.417,.314,.358],.054,.007)
 # meadow, flower clusters, scattered fallen leaves and snow crystals
 rng=random.Random(431+s)
 for i in range(60 if economy else 225):
  x,z=rng.uniform(-.78,.78),rng.uniform(-.78,.78)
  r=x*x+z*z
  if r>.64 or r<.128 or (z>.18 and abs(x+.04-.08*sin((z-.315)*11))<.107):continue
  y=.068*sqrt(1-r/.837**2)
  if winter:
   if i%4==0:ball('f4faff',[x,y+.005,z],[.015,.007,.011],N=8)
   continue
  for j in range(4):
   A=ry(j*1.57+i*3.74)@rz(.6)
   put(sculpt.blade,['','418732','317032','a64719'][s],[x,y,z],[.01,.011,.05],A@X.T)
  if i%3:continue
  h=rng.uniform(.059,.104)
  rod(pine,[x,y,z],[x,y+h,z],.003,6)
  for j in range(6):
   A=ry(j*pi/3)@rz(.35)
   put(sculpt.petal(7 if economy else 12),[snow,'ff82be','ffb00c','ffbd36'][s],A@[.015,0,0]+[x,y+h,z],[.018,.011,.008],A@X.T)
  ball(hot,[x,y+h+.006,z],.009,N=8)
 # Distinct seasonal plantings on both sides of the gate.
 if s in [1,2]:
  for j in [-1,1]:
   for i in range(5):
    x=j*(.177+.075*i)
    z=.554-.041*i+.014*j
    h=[.145,.214,.173,.245,.159][i]*(.78 if s==1 else 1)
    rod(pine,[x,.035,z],[x,h,z],.006)
    for k in [-1,1]:
     R=rz(k*.94)
     ball('459135',R@[0,.035,0]+[x,h*.62,z],[.016,.052,.013],R,12)
    A=ry(.22*j+.32*sin(i*3))@tr.transformations.rotation_matrix(-.35,[1,0,0])[:3,:3]
    p=np.array([x,h,z])
    if s==1:
     for k in range(6):
      R=A@ry(k*pi/3)@rz(.47)
      ball(['ff4076','ff9db9','f7d9fe'][i%3],R@[.019,.005,0]+p,[.014,.033,.022],R,12)
     ball('ffdb5e',p+[0,.023,0],.012)
    else:
     for k in range(12):
      R=A@rz(k*pi/6)
      ball('ffb600' if k%2 else 'ffe250',R@[.035,0,0]+p,[.022,.010,.007],R,10)
     ball('602915',p,[.024,.024,.014],A,16)
     for k in range(9):
      ball('c87416',A@rz(k*.698)@[.016,0,.011]+p,.003,N=8)
 if s==3:
  for i in range(100):
   a=rng.random()*6.28
   r=rng.uniform(.43,.79)
   x,z=r*sin(a),r*cos(a)
   y=.068*sqrt(1-r*r/.837**2)+.006
   R=ry(i*2.4)
   ball(['c8320e','ffb212','e8640b'][i%3],[x,y,z],[.034,.005,.016],R,10)
  for i in range(3):
   for j in [-1,1]:
    p=[j*(.25+i*.102),.119,.495-.041*i]
    for k in range(8):
     A=ry(k*pi/4)
     ball(['f58418','dc5110'][i%2],A@[0,0,.03]+p,[.024,.055,.028],A,12)
    rod(oak,p,np.add(p,[.012,.077,0]),.008)
 if winter:
  for j in [-1,1]:
   for i in range(4):
    x,z=j*(.16+.096*i),-.534+.024*i
    ball(snow,[x,.046,z],[.098,.068,.106],N=20)
  for i in range(3):
   p=[-.44+.103*i,.17,.336]
   for j in [-1,1]:
    ball(gold,np.add(p,[j*.019,0,0]),[.021,.009,.011],rz(j*.4),12)


 save(name)
(out/'scene.json').write_text(json.dumps(dict(schema_version=1,window=dict(title='桌上四季水晶球',size_m=[.91,.91,.91]),nodes=nodes),ensure_ascii=False,indent=2),encoding='utf-8')
