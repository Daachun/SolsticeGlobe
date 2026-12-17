"""Offline release audit of GLB layout, PBR layers, cutout data and APK contents."""
import json, struct, zipfile, hashlib, sys
from pathlib import Path
import numpy as np
root=Path(__file__).parent
source=root/'app/src/main/assets'
manifest=json.loads((source/'scene.json').read_bytes())
seasons=['winter','spring','summer','autumn']
assert [n['id'] for n in manifest['nodes'] if n['selectable']]==['guide']+['key_'+k for k in seasons]
assert not any(n['id'].startswith('low_') for n in manifest['nodes'])
apk=zipfile.ZipFile(sys.argv[1]) if len(sys.argv)>1 else None
assert manifest['window']['title']=='桌上四季水晶球'
assert (source/'optics.bundle').stat().st_size>100000
scenes=json.loads((source/'optics.scenes.json').read_bytes())
assert scenes['activeScenePath'] in {s['bundlePath'] for s in scenes['scenes']}
if apk:
 assert apk.getinfo('assets/optics.bundle').compress_type==zipfile.ZIP_STORED,'PICO requires uncompressed AssetBundle entries'
 assert apk.read('assets/optics.scenes.json')==(source/'optics.scenes.json').read_bytes()
 assert apk.read('assets/optics.bundle')==(source/'optics.bundle').read_bytes()
 assert set(n for n in apk.namelist() if n.endswith('.glb'))=={'assets/'+n['mesh']['path'] for n in manifest['nodes']}
 for n in apk.namelist():
  if n.endswith('.dex'):
   assert b'studio.solstice.globe.BENCH' not in apk.read(n),'diagnostic receiver in distributable'
from xml.etree import ElementTree as ET
res=source.parent/'res'
arrays=ET.parse(res/'values/drawables_3d.xml')
for k in ['icon_3d_list','icon_sdf_list']:
 layers=[a.text for a in arrays.find(f".//array[@name='{k}']")]
 assert len(layers)==len(set(layers))==4
 for item in layers:assert (res/(item[1:]+'.png')).is_file()
out={}
for node in manifest['nodes']:
 key=node['id']
 path=node['mesh']['path']
 b=(source/path).read_bytes()
 if apk:assert apk.read('assets/'+path)==b,path
 magic,version,length,js,kind=struct.unpack_from('<4sIII4s',b)
 assert magic==b'glTF' and version==2 and length==len(b) and kind==b'JSON'
 data=json.loads(b[20:20+js])
 def array(index):
  a=data['accessors'][index];v=data['bufferViews'][a['bufferView']]
  assert 'byteStride' not in v
  start=28+js+v.get('byteOffset',0)+a.get('byteOffset',0)
  width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
  ty={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
  return np.frombuffer(b,dtype=ty,count=width*a['count'],offset=start).reshape((-1,width))
 faces=masked=layers=0
 for mesh in data['meshes']:
  for prim in mesh['primitives']:
   attr=prim['attributes']
   pos=array(attr['POSITION'])
   normals=array(attr['NORMAL'])
   indices=array(prim['indices'])
   assert indices.max()<len(pos) and len(pos)==len(normals)
   assert np.isfinite(pos).all() and np.isfinite(normals).all()
   assert len(indices)%3==0
   faces+=len(indices)//3
   mat=data['materials'][prim['material']]
   if 'normalTexture' in mat:
    assert 'TEXCOORD_0' in attr
    assert 'metallicRoughnessTexture' in mat['pbrMetallicRoughness']
    layers+=1
   if key.removeprefix("low_") in seasons and mat["name"]!="finish_fde1a2":
    assert mat['alphaMode']=='MASK'
    alpha=array(attr['COLOR_0'])[:,3]
    assert alpha.min()>3 and alpha.max()<251
    masked+=1
 if key=='orbital':
  assert len(data['meshes'])==20 and faces<30000
  assert all('COLOR_0' in m['primitives'][0]['attributes'] for m in data['meshes'])
 if key.startswith("key_"):
  tint=['87e6ff','ff83ab','ffce43','ff7129'][seasons.index(key[4:])]
  assert any(m.get("name")==key+tint for m in data['meshes'])
 if key in seasons:
  assert masked>=25 and layers>=12 and 110000<faces<=200000
 if key.startswith("low_"):
  assert masked>=24 and faces<60000
 out[key]=dict(triangles=faces,masked=masked,pbr_maps=layers,bytes=len(b))
 print(key,faces,masked,layers)
if apk:assert apk.read('assets/scene.json')==(source/'scene.json').read_bytes()
(root/'evidence').mkdir(exist_ok=True)
(root/'evidence/mesh-report.json').write_text(json.dumps(out,indent=2))
