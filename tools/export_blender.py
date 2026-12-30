"""Run inside Blender 3.6+ with Three Seasons Hotel.blend active. Read-only."""
import bpy, numpy as np, json, struct, csv
from mathutils import Matrix
from pathlib import Path
root=Path(bpy.data.filepath)
assert root.name=='Three Seasons Hotel.blend'
folder=root.parent/'Hotel Explorer'/'public'
folder.mkdir(parents=True,exist_ok=True)
source=next(s for s in bpy.data.scenes if s.name.startswith('20  Coordination'))
site=bpy.data.collections['Site | Arrival']
graph=bpy.context.evaluated_depsgraph_get()
doc={'asset':{'version':'2.0','generator':'Three Seasons / Blender MCP / P01'},
 'scene':0,'scenes':[{'name':'Three Seasons Hotel','nodes':[]}],
 'meshes':[],'nodes':[],'accessors':[],'bufferViews':[],
 'materials':[{'name':'Architectural colours','pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.84},'doubleSided':True}]}
buf=bytearray()
meshes={}; anchors={}; labels={}; linked=set()
basis=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
def add(seq,v):
 seq.append(v);return len(seq)-1
def attr(a,position=False):
 assert len(a)>0 and np.isfinite(a).all()
 raw=a.tobytes()
 idx=add(doc['bufferViews'],{'buffer':0,'byteOffset':len(buf),'byteLength':len(raw),'target':34962})
 buf.extend(raw)
 acc={'bufferView':idx,'componentType':5126 if a.dtype==np.float32 else 5121,'count':len(a),'type':'VEC'+str(a.shape[1])}
 if position:acc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 if a.dtype==np.uint8:acc.update(normalized=True)
 return add(doc['accessors'],acc)
def mesh(m):
 m.calc_loop_triangles()
 tri=m.loop_triangles;nt=len(tri)
 if not nt:return None
 pos=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',pos)
 pos=pos.reshape((-1,3))[:,[0,2,1]].copy();pos[:,2]*=-1
 v=np.empty(nt*3,'i');tri.foreach_get('vertices',v)
 faces=np.empty(nt,'i');tri.foreach_get('polygon_index',faces)
 indices=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',indices)
 palette=np.array([list(mat.diffuse_color[:3])+[1.] if mat else [.4,.45,.47,1.] for mat in m.materials] or [[.4,.45,.47,1.]])
 cols=np.rint(255*palette.clip(0,1)).astype('uint8')[indices[faces]]
 p=pos[v].reshape((-1,3,3));normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
 lengths=np.linalg.norm(normal,axis=1);valid=lengths>1e-10
 if not valid.any():return None
 normal=normal[valid]/lengths[valid,None]
 att={'POSITION':attr(p[valid].reshape((-1,3)),True),'NORMAL':attr(np.repeat(normal,3,axis=0)),'COLOR_0':attr(np.repeat(cols[valid],3,axis=0))}
 return add(doc['meshes'],{'name':m.name,'primitives':[{'attributes':att,'material':0}]})
def vec(v):return [round(float(q),5) for q in v]
for collection in [*source.collection.children,site,bpy.data.collections['Gate | section']]:
 floor,role=collection.name.split(' | ',1)
 if floor=='Gate':floor,role='GT','Lanes'
 for o in collection.objects:
  if o.type not in ('MESH','FONT') or o in linked:continue
  linked.add(o)
  if o.type=='FONT':
   ev=o.evaluated_get(graph)
   try:mid=mesh(ev.to_mesh())
   finally:ev.to_mesh_clear()
  else:
   if o.data not in meshes:meshes[o.data]=mesh(o.data)
   mid=meshes[o.data]
  if mid is None:continue
  # Unlinked view layers can leave matrix_world stale for an inactive scene.
  assert o.parent is None and not o.constraints, o.name
  world=basis@o.matrix_basis@basis.transposed()
  meta={'level':floor,'layer':role}
  if 'Asset ID' in o:
   key=o['Asset ID'];meta['assetId']=key
   assert key not in anchors
   center=sum((world@(basis.to_3x3()@__import__('mathutils').Vector(c)) for c in o.bound_box),__import__('mathutils').Vector((0,0,0)))/8
   anchors[key]={'origin':vec(world.translation),'position':vec(center),'node':len(doc['nodes']),'name':o.name}
  if 'Terminates at' in o:meta['endpoint']=o['Terminates at']
  if floor=='Backbone':meta['to']=o.get('Destination','')
  node={'name':o.name,'mesh':mid,'matrix':[round(float(n),7) for row in world.transposed() for n in row],'extras':meta}
  doc['scenes'][0]['nodes'].append(add(doc['nodes'],node))
for f in ['B1','G','L1','L2','L3','R','GT']:
 for o in bpy.data.collections[f+' | Index'].objects:
  if o.type=='FONT' and ' | legend' in o.name and o.data.body[:1] in ('Z','U'):
   labels[f+'-'+o.data.body]=vec(basis.to_3x3()@o.location)
assert len(anchors)==607 and len(labels)==131,(len(anchors),len(labels))
doc['buffers']=[{'byteLength':len(buf)}]
obj=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf8')
obj+=b' '*(-len(obj)%4)
with (folder/'hotel.glb').open('wb') as fp:
 fp.write(struct.pack('<4sIII4s',b'glTF',2,len(obj)+len(buf)+28,len(obj),b'JSON'));fp.write(obj)
 fp.write(struct.pack('<I4s',len(buf),b'BIN\0'));fp.write(buf)
(folder.parent/'tools'/'anchors.json').write_text(json.dumps({'labels':labels,'assets':anchors},ensure_ascii=False),encoding='utf8')
print('Exported',len(doc['nodes']),'nodes',len(doc['meshes']),'unique meshes',len(anchors),'assets',len(labels),'labels',len(buf),'geometry bytes')
