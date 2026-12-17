"""Generate the PICO Spatial Editor USD material library from explicit MaterialX nodes.
Running this file changes only the local Optics source project. Pack it with pico-cli.
"""
import os
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

repo = Path(__file__).resolve().parent
sources = repo / "Optics/Sources"
assets = sources / "Assets"
assets.mkdir(parents=True,exist_ok=True)
editor = Path(os.environ.get("PICO_EDITOR_63", Path(os.environ["LOCALAPPDATA"])/"PICO/sdk/6.3/editor"))
library = editor / 'resources/materialx/libraries'
defs={}
for source in [library/'spatial_lib/spatial_lib_defs.mtlx',library/'stdlib/stdlib_defs.mtlx',library/'extend_lib/extend_defs.mtlx',
               library/'extend_lib/extend_stdlib_defs.mtlx',library/'bxdf/usd_preview_surface.mtlx']:
 for d in ET.parse(source).findall("nodedef"):
  defs[d.attrib['name']]=d
usdty={'float':'float','color3':'color3f','color4':'color4f','vector3':'float3','vector2':'float2','vector4':'float4',
       'matrix44':'matrix4d','integer':'int','boolean':'bool','filename':'asset','string':'string','surfaceshader':'token'}

def swatch():
 # A dark mirrored ball photographed beneath three broad soft light banks.
 # Only reflected radiance is stored here, without opacity, rim lines or geometry.
 y,x=np.mgrid[0:768,0:768]/767.
 u=x*2-1; v=1-y*2
 r2=u*u+v*v
 z=np.sqrt(np.maximum(1-r2,0))
 reflected=np.stack([2*u*z,2*v*z,2*z*z-1],axis=-1)
 def unit(x):return x/np.linalg.norm(x)
 def bank(d,axis,w,h,p=1.0):
  d=unit(d)
  tangent=unit(np.cross(axis,d))
  bitangent=np.cross(d,tangent)
  incidence=reflected@d
  xx=(reflected@tangent)/w
  yy=(reflected@bitangent)/h
  return (np.exp(-(xx*xx+yy*yy)**p)*np.maximum(incidence,0))[...,None]
 radiance=(bank([-.84,.72,-.42],[.35,.92,0],.20,.46,1.36)*[.9,.96,1.0]+
           bank([.71,.64,-.9],[-.22,.75,.19],.24,.53)*[.54,.76,.95]+
           bank([.15,.97,-.26],[.25,1,.0],.68,.1)*[.25,.37,.5]+
           bank([-.59,-.50,-.58],[.2,.85,0],.59,.23)*[.42,.267,.12]+
           bank([.48,.4,.55],[-.32,.85,.5],.6,.48)*[.036,.055,.08])
 radiance+=np.clip(1-z[...,None],0,1)**3*[.035,.075,.094]
 img=np.uint8(np.clip(1.055*radiance**(1/2.4)-.055,0,1)*255+.5)
 Image.fromarray(img).save(assets/'Studio.png')
 Image.new('RGBA',(4,4),(0,0,0,0)).save(assets/'Clear.png')

def encode(v,t):
 if isinstance(v,Node):
  assert v.t==t,(v.name,v.t,t)
  return '.connect = <'+v.path+'>'
 if t=='filename':return ' = @../Assets/'+v+'@'
 if t=='string':return ' = "'+v+'"'
 if t=='boolean':return ' = '+str(v).lower()
 return ' = '+str(v)

class Node:
 def __init__(self,name,t,path):
  self.name=name;self.t=t;self.path=path
 def binary(self,op,other):
  suff=self.t
  if self.t!='float' and (isinstance(other,(float,int)) or isinstance(other,Node) and other.t=='float'):
   suff+='FA'
  return node(op+'_'+suff,self,other)
 def __mul__(self,x):return self.binary('multiply',x)
 def __truediv__(self,x):return self.binary('divide',x)
 def __add__(self,x):return self.binary('add',x)
 def __sub__(self,x):return self.binary('subtract',x)
 def __neg__(self):return self*(-1.)
 def __getitem__(self,i):return node('extract_'+self.t,self,i)
 def xy(self):return node('combine2_vector2',self[0],self[1])
 def smooth(self,a,b):return node('smoothstep_float',self,a,b)
 def sat(self):return node('clamp_float',self,0.,1.)
 def rgb(self):return node('convert_'+self.t+'_color3',self)

def param(name,t,val):
 params.append('        '+usdty[t]+' inputs:'+name+encode(val,t))
 return Node(name,t,base+'.inputs:'+name)

def node(kind,*inputs,**kwargs):
 ident='ND_'+kind
 d=defs[ident]
 args={i.attrib['name']:i.attrib['type'] for i in d.findall('input')}
 values=dict(zip(args,inputs));values.update(kwargs)
 name='n'+str(len(nodes))+'_'+kind
 title='        def Shader "'+name+'"\n        {\n            uniform token info:id = "'+ident+'"\n'
 for key,v in values.items():
  t=args[key]
  title+='            '+usdty[t]+' inputs:'+key+encode(v,t)+'\n'
 t=d.find('output').attrib['type']
 title+='            '+usdty[t]+' outputs:out\n        }'
 nodes.append(title)
 return Node(name,t,base+'/'+name+'.outputs:out')

def material(name,build):
 global base,nodes,params
 base='/Root/'+name;nodes=[];params=[]
 surface=build()
 print(name,len(nodes),'nodes')
 return '\n'.join(['    def Material "'+name+'"','    {',*params,
  '        token outputs:mtlx:surface.connect = <'+surface.path+'>',
  *nodes,'    }','    def Sphere "Sample'+name+'" (prepend apiSchemas = ["MaterialBindingAPI"])',
  '    {','        rel material:binding = <'+base+'>','        double radius = 0.001','    }'])

def img(source,uv,ty='color3'):
 return node('image_'+ty,file=source,texcoord=uv,uaddressmode='clamp',vaddressmode='clamp',filtertype='linear')
def peak(rgb):
 return node('max_float',node('max_float',rgb[0],rgb[1]),rgb[2])
def eye(l,r):
 return node('_geometry_switch_cameraindex_'+l.t,l,r,l)
def lens():
 studioMap=param('StudioMap','filename','Studio.png')
 normal=node('normal_vector3','world')
 v=node('_surface_view_direction')
 matrix=node('_surface_world_to_view')
 def view(a):
  b=node('multiply_matrix44_vector4',matrix,node('combine4_vector4',a[0],a[1],a[2],0.0))
  return node('combine3_vector3',b[0],b[1],b[2])
 # View-space MatCap. Construct an orthonormal basis for the viewer at
 # the fragment, so a close-up sphere doesn't make the highlight slide.
 n=view(normal);d=view(v)
 tangent=node('normalize_vector3',node('crossproduct_vector3',(0.,1.,0.),d))
 up=node('crossproduct_vector3',d,tangent)
 nx=node('dotproduct_vector3',n,tangent)
 ny=node('dotproduct_vector3',n,up)
 f=node('dotproduct_vector3',normal,v).sat()
 lensXY=node('combine2_vector2',nx,ny)
 uv=lensXY*(.497,.497)+(.5,.5)
 studio=img(studioMap,uv)
 # Schlick and a softly polished inner interface.
 rim=(-f+1.)* (-f+1.)
 fog=rim*rim
 gain=param('Polish','float',.78)
 matcap=studio*gain
 # Use the same symmetric perspective as the two eye-aligned scene captures.
 project=d.xy()/node('max_float',d[2],.08)
 focal=param('Projection','vector2',(-.384,-.384))
 st=project*focal+(.5,.5)
 # Curvature displaces the view through a thin wall with IOR 1.51.
 rd=node('refract_vector3',-d,n,1./1.51)
 distortion=(rd+d).xy()*param('Wall','float',.018)
 displaced=st+distortion*(rim+.18)
 def stereo_tex(key,coord,ty):
  return eye(*[img(param(key+side,'filename','Clear.png'),coord,ty) for side in ['L','R']])
 detail=stereo_tex('Field',displaced,'color4')
 # The material render pass in 6.3 applies a small inset in texture space.
 # Keep calibration separate from ray construction for other runtimes.
 glareUV=st+param('Offset','vector2',(0.,-.018))
 light=stereo_tex('Glare',glareUV,'color3')
 effect=param('Active','float',0.)
 bend=detail[3].sat()*rim*effect*.62
 blurred=light*param('Bloom','float',9.)*effect
 # Soft local return from the two lanterns and the festive tree onto the glass.
 # Their contribution is fixed in radiance, so it stands out against a dark IBL.
 pos=node('position_vector3','object')
 def pool(p,k):
  delta=pos-p
  dist=node('dotproduct_vector3',delta,delta)
  q=node('divide_float',1.,dist*k+1.)
  return q*q
 spill=(pool((.251,.267,.678),14.)+pool((-.251,.267,.678),14.)+
        pool((-.465,.78,.296),11.)*.31)*param('Lamp','float',.9)
 warmth=spill.rgb()*(1.26,.46,.085)
 # Keep the lens optically clear between highlights. Physical IBL and point
 # lights are shaded by the preview surface, the MatCap only adds soft lights.
 emission=matcap+blurred+detail.rgb()*bend+warmth
 alpha=(rim*.08+fog*.12+.028+bend+peak(matcap)*.16+spill*.27).sat()
 return node('UsdPreviewSurface_surfaceshader',diffuseColor=(.06,.096,.12),
             emissiveColor=emission,opacity=alpha,metallic=.015,roughness=.155,ior=1.51)

def edge():
 # Sample the same interpolated noise scalar used for alpha testing in the PBR pass.
 sample=node('geomcolor_color4',0)
 delta=node('absval_float',sample[3]-param('Cut','float',.5))
 core=-delta.smooth(.001,.012)+1.
 glow=-delta.smooth(.001,.041)+1.
 radiance=param('Hue','color3',(.3,1.,2.))*(core*.86+glow*.28)
 return node('_unlit_surfaceshader',color=radiance,applyPostProcessToneMap=True)

def gaussian(horizontal):
 source=param('Radiance','filename','Clear.png')
 step=param('Delta','vector2',(1./448,0.) if horizontal else (0.,1./448))
 uv=node('texcoord_vector2',0)
 def tap(k):
  col=img(source,uv+step*k) if k else img(source,uv)
  if horizontal:
   # Soft threshold before filtering, then a firefly clamp.
   col=node('clamp_color3FA',col,0.,5.0)
   col=col*peak(col).smooth(.86,1.46)
  return col
 total=tap(0)*.232
 for k,w in [(1.38,.228),(3.22,.112),(6.4,.044)]:
  total=total+(tap(k)+tap(-k))*w
 return node('_unlit_surfaceshader',color=total,applyPostProcessToneMap=False)

if __name__=='__main__':
 swatch()
 text='#usda 1.0\n(\n    defaultPrim = "Root"\n    metersPerUnit = 1\n    upAxis = "Y"\n)\n\ndef Xform "Root"\n{\n'
 text+=material('Lens',lens)+'\n'
 text+=material('Edge',edge)+'\n'
 text+=material('BrightX',lambda:gaussian(True))+'\n'
 text+=material('SoftY',lambda:gaussian(False))+'\n}\n'
 (sources/'Scenes/Hi.usda').write_text(text,encoding='utf-8')
