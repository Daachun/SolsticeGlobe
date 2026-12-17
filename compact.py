"""Share equal texture references so the native importer can reuse each image."""
import json,struct
from pathlib import Path

def compact(blob):
 size=struct.unpack_from('<I',blob,12)[0]
 doc=json.loads(blob[20:20+size])
 if not doc.get('textures'):return blob
 images=[];textures=[];mapping={}
 for i,tex in enumerate(doc['textures']):
  image=doc['images'][tex['source']]
  if image not in images:images.append(image)
  entry=dict(tex,source=images.index(image))
  if entry not in textures:textures.append(entry)
  mapping[i]=textures.index(entry)
 doc['images']=images
 doc['textures']=textures
 for mat in doc['materials']:
  for block in [mat,mat['pbrMetallicRoughness']]:
   for key,o in block.items():
    if key.endswith('Texture'):o['index']=mapping[o['index']]
 encoded=json.dumps(doc,separators=(',',':')).encode('utf8')
 encoded+=b' '*(-len(encoded)%4)
 tail=blob[20+size:]
 return struct.pack('<4sIII4s',b'glTF',2,len(encoded)+20+len(tail),len(encoded),b'JSON')+encoded+tail
if __name__=='__main__':
 for path in Path('app/src/main/assets/assets').glob('*.glb'):
  data=compact(path.read_bytes())
  assert data==compact(data)
  path.write_bytes(data)
