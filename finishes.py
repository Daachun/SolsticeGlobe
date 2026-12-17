"""Tileable material data synthesized from periodic height fields. No external artwork."""
from functools import lru_cache
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
from math import pi

@lru_cache(None)
def maps(kind):
 size=512 if kind in ('larch','brushed') else 256
 rng=np.random.default_rng(438)
 y,x=np.mgrid[0:size,0:size]/size
 def noise(sigma):
  field=gaussian_filter(rng.standard_normal(x.shape),sigma,mode="wrap")
  return field/field.std()
 if kind=='larch':
  wave=2*pi*(16*y+.32*np.sin(2*pi*x+.65*np.sin(4*pi*y))+.14*noise((16,35)))
  grain=np.sin(wave)+.46*np.cos(2.7*np.sin(wave)+wave*3)+noise((.6,12))*.63
  h=grain*.38+.34*noise((1,18))+.074*noise(.6)
  c=.75+.145*grain+.05*noise((5,29))
  rough=.86-.1*h
 elif kind=='brushed':
  h=.018*noise((.45,9))+.004*noise(.6)
  c=.935+h*1.65+.038*noise(8)
  rough=.70+h*3
 elif kind=='slate':
  h=.10*noise(.82)+.18*noise(4)+.41*noise(13)
  c=.78+h*.24
  rough=.84+h*.21
 elif kind=='powder':
  h=noise(.58)*.023+noise(3)*.046+noise(14)*.103
  c=.969+.019*noise(2)
  rough=.84+.086*noise(.66)
 else:
  h=.06*noise(1)+.09*noise(4)
  c=.87+.073*noise(7)+.045*noise(2)
  rough=.92+.04*noise(2)
 dx=(np.roll(h,1,1)-np.roll(h,-1,1))
 dy=(np.roll(h,1,0)-np.roll(h,-1,0))
 n=np.stack([dx,dy,np.ones_like(h)],2)
 n=n/np.linalg.norm(n,axis=-1,keepdims=True)
 def img(rgb):return Image.fromarray(np.uint8(np.clip(rgb*255,0,255)))
 return img(np.stack([c,c,c],2)),img(.5+.5*n),img(np.stack([np.ones_like(c),rough,np.ones_like(c)],2))

def finish(m,c,mat):
 kind=None
 if c in ('a4462c','93392c','b45132','53231c','bf7c4a','235648','824228','a45a38'):kind='larch'
 if c in ('d8a352','92502c','112837'):kind='brushed'
 if c in ('793431','9b4431','a65b4d','29394c','384053','8597ab','84645b'):kind='slate'
 if c in ('e1f4ff','f4faff'):kind='powder'
 if c in ('91c451','589541','bc6426'):kind='meadow'
 if not kind:return None
 x,y,z=m.vertices.T
 if kind=='larch':uv=np.stack([(x+.66*z)*2.1,y*2.93+z*.42],1)
 elif kind=='brushed':uv=np.stack([x-z*.79,y*3+z*.35],1)
 else:uv=np.stack([x+z*.31,z-y*.82],1)*3.1
 mat.baseColorTexture,mat.normalTexture,mat.metallicRoughnessTexture=maps(kind)
 return uv
