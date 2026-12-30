import {Box3, Vector3, BufferGeometry, Sphere} from 'three'
import {surfaceLookup,setFinishes,makeFinish,wayfinding} from './finishes'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

export const systems={
 blue:['Network','#2862c7'],green:['Wireless','#078353'],red:['CCTV','#d53f52'],
 orange:['Access control','#d46b1c'],purple:['Servers','#8552b8'],cyan:['Cabling','#008ba2']
}
export const short={R:'R',L3:'03',L2:'02',L1:'01',G:'G',B1:'B1',GT:'GT'}
export const roomBy={},assetBy={},levelBy={}
export const url=path=>import.meta.env.BASE_URL+path
async function json(name){
 const response=await fetch(url(name+'.json'))
 if(!response.ok) throw Error('Could not load '+name)
 return response.json()
}
// Share vertex buffers between the full plan and the walk. Smaller bounds let
// the renderer skip entire banks of rooms behind or beside the visitor.
function walkCells(geometry){
 const pos=geometry.attributes.position
 if(pos.count<6000||geometry.index)return null
 const pt=new Vector3(),cells=new Map()
 for(let i=0;i<pos.count;i+=3){
  const key=Math.floor(pos.getX(i)/7.5)+128*Math.floor(pos.getZ(i)/7.5)
  if(!cells.has(key))cells.set(key,{indices:[],bounds:new Box3()})
  const cell=cells.get(key)
  for(let j=i;j<i+3;j++){
   cell.indices.push(j)
   cell.bounds.expandByPoint(pt.fromBufferAttribute(pos,j))
  }
 }
 if(cells.size<2)return null
 return Array.from(cells.values(),({bounds,indices})=>{
  const geo=new BufferGeometry()
  for(const [key,attr] of Object.entries(geometry.attributes))geo.setAttribute(key,attr)
  geo.setIndex(indices)
  geo.boundingBox=bounds
  geo.boundingSphere=bounds.getBoundingSphere(new Sphere())
  return geo
 })
}
export async function readModel(progress){
 const [{rooms,floors},devices,nav,gltf]=await Promise.all([json('rooms'),json('equipment'),json('architecture'),
  new GLTFLoader().loadAsync(url('hotel.glb'),e=>progress(e.total ? Math.round(e.loaded/e.total*91) : 32))])
 rooms.forEach(r=>roomBy[r.id]=r)
 devices.forEach(a=>assetBy[a.id]=a)
 floors.forEach(f=>levelBy[f.id]=f)
 const byGroup=new Map(),groups=[],surfaceMap=surfaceLookup(nav.materials)
 gltf.scene.updateMatrixWorld(true)
 gltf.scene.traverse(obj=>{
  if(!obj.isMesh)return
  const {level,layer,assetId}=obj.userData
  const asset=assetBy[assetId]
  const color=asset?.color||(/^(Mount|Hangers) /.test(layer)?layer.split(' ')[1]:undefined)
  const overhead=asset?.mount==='Soffit mount'||layer.startsWith('Hangers ')
  const id=[level,layer,color||'',overhead?'overhead':''].join('|')
  if(!byGroup.has(id))byGroup.set(id,{level,layer,color,overhead,parts:[]})
  byGroup.get(id).parts.push(obj.geometry.clone().applyMatrix4(obj.matrixWorld))
 })
 for(const [id,g] of byGroup){
  const {parts,...info}=g
  const geometry=parts.length===1?parts[0]:mergeGeometries(parts)
  if(!geometry)throw Error('Unsupported model geometry in '+id)
  setFinishes(geometry,surfaceMap,levelBy[g.level]?.elevation||0)
  geometry.computeBoundingBox()
  if(g.layer==='Leaves'){
   const doors=nav.levels[g.level].doors
   const coords=geometry.getAttribute('position'),closed=coords.array.slice()
   const step=coords.count/doors.length
   if(step!==7*36)throw Error('Door mesh no longer matches its schedule')
   info.leaves={doors,coords,closed,step,factors:new Float32Array(doors.length)}
  }
  const cells=g.layer==='Leaves'||['Site','Backbone'].includes(g.level)?null:walkCells(geometry)
  groups.push({...info,id,geometry,cells})
  if(parts.length>1)parts.forEach(a=>a.dispose())
 }
 const material=makeFinish(nav,floors)
 return {rooms,floors,devices,groups,material,nav,boards:wayfinding(nav,levelBy)}
}
export function levelOffset(f,mode){
 const level=levelBy[f]
 if(mode!=='stack'||!level)return 0
 return ({B1:-11,G:0,L1:11,L2:22,L3:33,R:44,GT:0})[f]-level.elevation
}
export function showGroup(g,s){
 const {mode,floor,walk,layers}=s
 const plan=mode==='floor', {level,layer,color}=g
 if(level==='Site')return mode==='building'||walk&&floor==='GT'
 if(level==='Backbone')return mode==='building'&&layers.trays
 if(plan&&level!==floor){
  if(!walk||level==='GT'||floor==='GT')return false
  const all=['B1','G','L1','L2','L3','R']
  if(Math.abs(all.indexOf(level)-all.indexOf(floor))!==1)return false
  if(!['Stairs','Deck','Partitions','FullHeight','Ceiling'].includes(layer))return false
 }
 if(layer==='Lanes')return mode!=='building'&&!walk
 if(['FullHeight','Leaves','Ceiling'].includes(layer))return mode==='building'||walk
 if(layer==='Envelope')return mode==='building'||level==='R'||walk
 if(g.overhead&&plan&&!walk)return false
 if(layer==='Trays')return layers.trays
 if(layer==='Drops')return layers.drops
 if(color)return layers[color]
 return true
}
export function roomAt(f,x,z){
 return levelBy[f]?.roomIds.map(k=>roomBy[k]).filter(r=>
  Math.abs(x-r.position[0])<r.width/2&&Math.abs(z-r.position[2])<r.depth/2)
  .sort((a,b)=>a.width*a.depth-b.width*b.depth)[0]
}
export function frameFor({floor,mode,target,walk,top},aspect){
 const asset=assetBy[target],room=roomBy[target]
 const h=levelBy[floor].elevation
 if(walk){
  const zone=room||roomBy[asset?.roomId]
  const p=new Vector3(...(zone?.position||({G:[56,0,-11.9],B1:[33,0,-9],GT:[54,0,-11],R:[57,0,-9],L3:[54,0,-10]})[floor]||[30,0,-9]))
  p.y=h+1.64
  const aim=p.clone().add(new Vector3(0,-.18,-1))
  if(zone?.code.startsWith('U')){
   const dir=Number(zone.code.slice(1))<=18?1:-1
   p.x-=.68
   p.z-=dir*.89
   aim.set(p.x+.68,h+1.04,p.z+dir*2.94)
  }else if(['G-Z16','G-Z17','L1-Z09','L2-Z09','L3-Z12','GT-Z01'].includes(zone?.id)){
   p.z+=zone.depth*.35
   aim.set(p.x,h+1.13,p.z-zone.depth*.65)
  }else if((!zone&&['L1','L2','B1'].includes(floor))||/Passage|corridor/i.test(zone?.name))aim.set(p.x+(p.x>42?-5:5),p.y-.16,p.z)
  else if((!zone&&floor==='G')||zone?.id==='G-Z01'){
   p.set(56.54,h+1.64,-12.88);aim.set(55.5,h+1.27,-9.22)
  }else if(asset){p.copy(new Vector3(...asset.position));p.y=h+1.64;p.z+=1.35}
  if(asset)aim.set(...asset.position)
  return {p,aim}
 }
 let lo=[-.9,h,-28.5],hi=[68,h+2.8,.72]
 if(floor==='GT'){lo=[45.1,0,-.01+7.25];hi=[61.5,3,15.5]}
 if(mode==='building'){lo=[-4,0,-29];hi=[72,18,16]}
 if(mode==='stack'){lo=[-.6,-11,-28];hi=[68,48,4]}
 if(room||asset){
  let [x,y,z]=(room||asset).position
  const w=room?Math.max(room.width,4.8):2.5,d=room?Math.max(room.depth,4.2):2.6
  lo=[x-w*.62,room?h:y-.7,z-d*.62];hi=[x+w*.62,room?h+2.8:y+.78,z+d*.62]
 }
 const box=new Box3(new Vector3(...lo),new Vector3(...hi)),aim=box.getCenter(new Vector3())
 const portrait=aspect<.8&&!top&&!asset&&!room&&mode==='floor'&&floor!=='GT'
 const vec=new Vector3(...(top?[0,1,.0001]:mode==='building'?[.49,.45,1]:mode==='stack'?[.32,.47,1]:asset?[.3,.66,1]:room?[.28,1.24,1]:portrait?[1,1.85,.145]:[.33,1.25,1])).normalize()
 const right=new Vector3().crossVectors(new Vector3(0,1,0),vec).normalize()
 const up=new Vector3().crossVectors(vec,right)
 const t=Math.tan(Math.PI*15/180)
 let d=0
 for(const x of [lo[0],hi[0]])for(const y of [lo[1],hi[1]])for(const z of [lo[2],hi[2]]){
  const v=new Vector3(x,y,z).sub(aim)
  d=Math.max(d,v.dot(vec)+Math.max(Math.abs(v.dot(right))/(t*aspect*.9),Math.abs(v.dot(up))/(t*.785)))
 }
 if(!room&&!asset&&mode==='floor'&&floor!=='GT'&&!top){
  d*=portrait?.95:.91
  if(!portrait)aim.addScaledVector(up,-2.85)
 }
 return {aim,p:aim.clone().addScaledVector(vec,d)}
}
