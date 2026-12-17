"""Art direction for the native layered icon. Run under Blender 5 in a fresh background process."""
import bpy,math,random,sys,os
from math import sin,cos,pi,sqrt,atan2
from mathutils import Vector
from pathlib import Path
if not bpy.app.background:
 raise RuntimeError('Use --background --factory-startup')
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
out=Path(__file__).resolve().parent/'emblem'
out.mkdir(exist_ok=True)
s.render.engine='CYCLES'
try:
 pref=bpy.context.preferences.addons["cycles"].preferences
 pref.compute_device_type='OPTIX'
 pref.get_devices()
 if any(d.type=='OPTIX' for d in pref.devices):
  for d in pref.devices:d.use=d.type=='OPTIX'
  s.cycles.device='GPU'
except Exception as e:print(e)
s.cycles.samples=int(os.getenv("ICON_SAMPLES","56"))
s.cycles.use_denoising=True
s.cycles.max_bounces=6
s.cycles.transparent_max_bounces=12
s.render.resolution_x=s.render.resolution_y=1024
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new("North")
s.world.color=(.26,.395,.61)
s.view_settings.exposure=.2
random.seed(127)
layers=['horizon','snowfall','house','crystal']
L=0
def obj(name,data):
 ob=bpy.data.objects.new(name,data)
 s.collection.objects.link(ob)
 return ob
def normal(d):
 return Vector(d).normalized()
def toward(ob,pt):
 ob.rotation_euler=(Vector(pt)-ob.location).to_track_quat('-Z','Y').to_euler()
def clr(hexcode):
 return tuple((k/255.)**2.2 for k in bytes.fromhex(hexcode))+(1.,)
def enamel(name,hexcode,metal=.0,rough=.31,light=0,coat=.14):
 mat=bpy.data.materials.new(name)
 mat.use_nodes=True
 p=mat.node_tree.nodes.get('Principled BSDF')
 for key,val in [('Base Color',clr(hexcode)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.15),('Emission Color',clr(hexcode)),('Emission Strength',light)]:
  p.inputs[key].default_value=val
 return mat
def assign(ob,mat,smooth=True,bevel=0.):
 ob['Layer']=L
 if mat:ob.data.materials.append(mat)
 if bevel:
  b=ob.modifiers.new("Roundover",'BEVEL')
  b.width=bevel;b.segments=6;b.harden_normals=True
  ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 if smooth:
  for p in ob.data.polygons:p.use_smooth=True
 return ob
def mesh(name,v,f,mat,smooth=True,bevel=0.):
 m=bpy.data.meshes.new(name)
 m.from_pydata(v,[],f);m.update()
 return assign(obj(name,m),mat,smooth,bevel)
def cube(c,size,mat,rad=.025):
 x,y,z=c;w,d,h=[k/2 for k in size]
 v=[(a*w,b*d,j*h) for j in [-1,1] for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
 ob=mesh('Rounded',v,f,mat,True,rad)
 ob.location=c
 return ob
def ball(c,r,mat,N=48):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=N,ring_count=N//2,location=c)
 ob=bpy.context.object
 ob.scale=(r,)*3 if type(r) in (float,int) else r
 return assign(ob,mat)
def stick(a,b,r,mat,n=24):
 a,b=Vector(a),Vector(b)
 bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=(b-a).length,location=(a+b)*.5)
 ob=bpy.context.object
 ob.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
 return assign(ob,mat,True,min(.008,r/3))
def turn(profile,mat,c=(0,0,0),N=128,wave=0.):
 v=[];f=[]
 for j,(z,r) in enumerate(profile):
  for i in range(N):
   a=2*pi*i/N
   v.append((r*cos(a),r*sin(a),z+wave*r*(cos(a*6)+.4*sin(a*3))))
   if j:
    p=(j-1)*N
    q=(i+1)%N
    f.append((p+i,p+q,p+q+N,p+i+N))
 ob=mesh('Turned',v,f,mat)
 ob.location=c
 return ob
def disc(z,r,h,mat,bevel=.02):
 return stickZ(z,r,h,mat,bevel)
def stickZ(z,r,h,mat,bevel):
 bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=r,depth=h,location=(0,0,z))
 return assign(bpy.context.object,mat,True,bevel)
def star(c,r,mat,spikes=4):
 count=spikes*2
 v=[(0,-.26*r,0),(0,.18*r,0)]
 f=[]
 for i in range(count):
  a=pi*2*i/count
  d=r if i%2==0 else (.32 if spikes==4 else .52)*r
  v.append((d*sin(a),0,d*cos(a)))
  f.extend([(0,2+(i+1)%count,i+2),(1,2+i,2+(i+1)%count)])
 ob=mesh('Star',v,f,mat,False)
 ob.location=c
 return ob
cam=obj('Camera',bpy.data.cameras.new('Miniature'))
cam.data.type='ORTHO'
cam.data.ortho_scale=2.78
cam.location=(0,-7.6,1.15)
toward(cam,(0,0,.039))
s.camera=cam
def area(c,color,w,size,target=(0,0,0),shape='DISK',stretch=1):
 l=bpy.data.lights.new("Softbox",'AREA')
 l.energy=w;l.shape=shape;l.size=size;l.color=clr(color)[:3]
 if shape=='RECTANGLE':l.size_y=stretch
 ob=obj('Softbox',l);ob.location=c;toward(ob,target)
 return ob
area((-2.35,-3.4,3.9),'fff5df',246,2.6,shape='RECTANGLE',stretch=1.5)
area((3,-2,1.2),'aff6ff',132,1.3,shape='RECTANGLE',stretch=2.5)
area((.8,1.5,3.2),'bddaff',338,1.8)
area((-2.3,.6,.85),'58cbff',104,1.)
area((-3.,-.26,2.4),"caf6ff",230,.52,shape="RECTANGLE",stretch=2.9)
area((0,-2,.2),'fff2cf',31,.81)
metal=enamel('Warm gold','fcb353',.88,.19,.038)
brass=enamel('Antique brass','af5e26',.7,.26)
navy=enamel('Peacock','092b44',.33,.25,.05,.55)
fir=enamel('Balsam','007668',.055,.33)
red=enamel('Vermilion','b62012',.07,.27,.024)
edge=enamel('Mahogany','612e13',.075,.28)
snow=enamel('Snowdrift','ecf7ff',0,.416)
milk=enamel('Warm white','ffeed4',.01,.21,.5)
glow=enamel('Ambience','ffb031',.06,.3,4.95)
ice=enamel('Stars','c4f6ff',.1,.27,1.7)
goldStar=enamel('Topper','ffb029',.68,.21,.82)

def sky(name,stops):
 mat=enamel(name,"ffffff")
 ns=mat.node_tree.nodes
 link=mat.node_tree.links.new
 vect=ns.new('ShaderNodeTexCoord')
 xyz=ns.new('ShaderNodeSeparateXYZ')
 link(vect.outputs["Generated"],xyz.inputs[0])
 ramp=ns.new('ShaderNodeValToRGB')
 link(xyz.outputs['Z'],ramp.inputs[0])
 cr=ramp.color_ramp;cr.elements.remove(cr.elements[1])
 for i,(val,tint) in enumerate(stops):
  e=cr.elements.new(val) if i else cr.elements[0]
  e.position=val;e.color=clr(tint)
 cr.interpolation="EASE"
 light=ns.new("ShaderNodeEmission")
 link(ramp.outputs[0],light.inputs[0])
 light.inputs[1].default_value=1.14
 link(light.outputs[0],ns['Material Output'].inputs[0])
 return mat

L=0
polar=sky("Polar evening",[(0,'052053'),(.17,'04163b'),(.43,'144e70'),(.65,'2ba0b3'),(.99,'08103b')])
cube((0,2,-.30),(3.9,.01,3.17),polar,0)
L=1
back=sky("Snow sky",[(.0,"58c1ed"),(.18,'286bad'),(.6,'182e77'),(1,'070c3e')])
# Far wall of the miniature, backed by a gradient. The view stays open along the lower rail.
C=.157
profile=[(cos(a),sin(a)) for a in [2.289-i*2.289/119 for i in range(120)]]
turn(profile,back,(0,0,C))
for i in range(32):
 x=random.uniform(-.92,.92)
 z=random.uniform(-.27,1.09)
 if x*x+(z-C)**2>.845 or (x+.416)**2+(z-.747)**2<.042:continue
 r=random.uniform(.007,.020)
 if i%5==0:star((x,-1.07,z+.15),r*1.9,ice)
 else:ball((x,-1.07,z+.15),r,ice,16)
# The upper left holds the moon without crossing the safe circle on a rounded launcher tile.
moon=enamel("Lune","ffbd50",.26,.16,1.18)
# Crescent as the region between two offset arcs with shared tips.
delta=.115;radius=.142
alpha=math.acos(delta*.5/radius)
v=[];f=[]
for i in range(61):
 u=i/60
 for x,a in [(0,alpha+(2*pi-2*alpha)*u),(delta,pi-alpha+2*alpha*u)]:
  xx=x+radius*cos(a);zz=radius*sin(a)
  v.append((-.424+.72*xx-.69*zz,-1.05,.89+.69*xx+.72*zz))
 if i:f.append((i*2-2,i*2,i*2+1,i*2-1))
m=mesh('Crescent',v,f,moon,False)
m.modifiers.new('Depth','SOLIDIFY').thickness=.035
b=m.modifiers.new('Lustre','BEVEL')
b.width=.009;b.segments=4
for x,z,r in [(.501,.801,.045),(.087,.941,.055),(-.713,.42,.038),(.8,.334,.044),(-.172,.639,.026)]:star((x,-1.032,z+.141),r,ice)
L=2
# Turned brass and vitreous enamel plinth
disc(-.869,.75,.16,brass,.046)
disc(-.911,.77,.079,metal,.039)
disc(-.738,.768,.287,navy,.061)
disc(-.799,.766,.023,metal,.01)
disc(-.628,.79,.079,brass,.024)
disc(-.555,.812,.115,metal,.051)
disc(-.50,.765,.082,milk,.04)
ball((0,0,-.478),(.76,.75,.13),snow)
def jewel(z,rad,mat,y):
 stick((0,y,z),(0,y-.043,z),rad,mat,72)
jewel(-.724,.164,metal,-.747)
jewel(-.724,.137,navy,-.792)
for i in range(6):
 a=i*pi/3
 stick((0,-.847,-.724),(.104*sin(a),-.847,-.724+.104*cos(a)),.013,milk)
 for sign in [-1,1]:
  p=a+.353*sign
  stick((.05*sin(a),-.847,-.724+.05*cos(a)),(.081*sin(p),-.847,-.724+.081*cos(p)),.009,milk)
for k in [-1,1]:
 for j in range(3):
  a=(.339+j*.112)*k
  ball((.769*sin(a),-.769*cos(a),-.722),.022-.003*j,metal,20)
# A chalet with a glowing round window, deep sills and two sloping vanilla snowcaps.
X=.087
cube((X,.02,-.218),(.746,.581,.54),red,.047)
g=mesh('Gable',[(X+j*.383,y,.022 if j else .424) for y in [-.272,.312] for j in [-1,0,1]],
       [(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],red,True,.017)
for k in [-1,1]:
 roof=cube((X+k*.229,.016,.202),(.729,.819,.12),edge,.048)
 roof.rotation_euler.y=k*.779
 cap=cube((X+k*.211,.014,.266),(.782,.877,.156),snow,.077)
 cap.rotation_euler.y=k*.779
for i in [-1,1]:
 cube((X+.322*i,-.267,-.194),(.048,.035,.408),edge,.015)
for a,rad,mat in [(-.258,.235,edge),(-.31,.204,metal),(-.346,.173,glow)]:
 stick((X,a,-.099),(X,a-.045,-.099),rad,mat,90)
cube((X,-.402,-.099),(.031,.041,.382),edge,.012)
cube((X,-.402,-.099),(.38,.041,.031),edge,.012)
cube((X,-.307,-.334),(.527,.147,.066),snow,.032)
cube((.329,.063,.412),(.155,.19,.389),red,.023)
cube((.329,.063,.58),(.22,.24,.078),edge,.033)
cube((.329,.063,.627),(.242,.259,.083),snow,.04)
for i in range(3):ball((.323+.041*i,.06,.712+.074*i),(.04+.011*i,.045,.032+.01*i),milk)
def tree(x,y,z,h):
 for j in range(3):
  r=h*(.302-.049*j);top=h*.343
  for cap in [0,1]:
   rr=r*(1.-.073*cap)
   prof=[(.0,.005),(.014,rr*.72),(.036,rr*.95),(.051,rr),(top*.282,rr*.974),(top*.74,rr*.384),(top,.15*rr),(top+.006,.003)]
   turn(prof,snow if cap else fir,(x,y,z+j*h*.224+.057*cap),72,.085)
 star((x,y-.02,z+.887*h),.082,goldStar,5)
tree(-.471,-.256,-.47,.987)
tree(.553,-.245,-.479,.72)
for x,y,z,r in [(-.326,-.52,-.407,.117),(.5,-.455,-.417,.096),(.28,-.536,-.42,.071)]:ball((x,y,z),(r,r,r*.78),snow)
L=3


# The near wall remains an independent, alpha-bearing SDF layer.
crystal=enamel("Cut glass","6bc2e9",.62,.067,.13,.74)
ns=crystal.node_tree.nodes
link=crystal.node_tree.links.new
n=ns.new('ShaderNodeLayerWeight');n.inputs['Blend'].default_value=.41
fade=ns.new('ShaderNodeValToRGB')
ramp=fade.color_ramp
ramp.elements[0].color=(.003,.003,.003,1)
for i,v in [(.18,.023),(.34,.105),(.62,.53),(.80,.98)]:
 e=ramp.elements.new(i);e.color=(v,v,v,1)
link(n.outputs['Facing'],fade.inputs[0])
mix=ns.new('ShaderNodeMixShader')
link(fade.outputs[0],mix.inputs[0])
link(ns.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
link(ns.get('Principled BSDF').outputs[0],mix.inputs[2])
link(mix.outputs[0],ns['Material Output'].inputs[0])
# Only the front hemisphere, with the base cut to clear the snow bed.
v=[];f=[]
for j in range(136):
 a=2.295-2.294*j/135.
 for i in range(217):
  t=-pi*.56+i/216*pi*1.12
  v.append((1.016*sin(a)*sin(t),-1.016*sin(a)*cos(t),C+1.016*cos(a)))
  if i and j:
   q=j*217+i
   f.append((q-218,q-217,q,q-1))
mesh('Crystal',v,f,crystal)
for x,z,r in [(-.684,.752,.093),(.713,.632,.117),(-.807,.248,.037),(-.634,.17,.016),(.773,.109,.025),
              (.632,.77,.018),(-.284,.635,.027),(.092,.867,.027),(.356,.212,.018),(-.421,.461,.019),(-.745,-.064,.019)]:
 y=-sqrt(max(.04,1.-x*x-(z-C)**2))
 if r>.034:star((x,y,z),r,milk)
 else:ball((x,y,z),r,milk,16)
for i,label in enumerate(layers):
 if os.getenv('ICON_ONLY') and label not in os.getenv('ICON_ONLY').split(','): continue
 for ob in s.objects:
  if 'Layer' in ob:ob.hide_render=ob["Layer"]!=i
 s.render.filepath=str(out/(label+'.png'))
 bpy.ops.render.render(write_still=True)
 print('Saved icon layer:',label,flush=True)
