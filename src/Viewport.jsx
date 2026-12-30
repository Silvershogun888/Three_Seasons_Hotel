import React,{useRef,useEffect,useMemo,useLayoutEffect} from 'react'
import {StairIcon,placeWalker,moveWalker,Portals} from './Walk'
import {Canvas,useThree,useFrame} from '@react-three/fiber'
import * as THREE from 'three'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {roomAt,frameFor,showGroup,levelOffset,assetBy,levelBy,roomBy,systems} from './model'
import { BedDouble,Video, Radio, DoorOpen, Network, Server, Cable, Utensils, Car, Waves, ConciergeBell, Dumbbell, CookingPot, Monitor, PanelsTopLeft, Shirt, MapPin, KeyRound, Building2 } from 'lucide-react'

export function icon(item){
 if(item.color)return ({red:Video,green:Radio,blue:Network,orange:KeyRound,purple:Server,cyan:Cable})[item.color]
 const n=item.name
 for(const [pattern,Icon] of [[/Unit|Penthouse$/,BedDouble],[/IT suite|Telecom/,Server],[/CCTV/,Monitor],[/Reception|desk/i,ConciergeBell],[/Pool|Spa/,Waves],[/Gym/,Dumbbell],[/Dining|dining/,Utensils],[/Kitchen/,CookingPot],[/Parking|parking|Ramp|Vehicle|aisle|lane/,Car],[/Laundry/,Shirt],[/Conference/,PanelsTopLeft],[/entrance|entry|lobby/i,DoorOpen],[/floor|Basement|Rooftop/,Building2]]){
  if(pattern.test(n))return Icon
 }
 return MapPin
}

function LayerMeshes({data,s,select}){
 const groups=useMemo(()=>data.groups.filter(g=>showGroup(g,s)),[data,s.floor,s.mode,s.layers,s.walk,s.target,s.pins])
 const target=assetBy[s.target]||roomBy[s.target]
 const room=roomBy[s.target]
 function pick(e){
  if(e.delta>5||s.walk||s.mode!=='floor'||e.button!==0)return
  e.stopPropagation()
  const {x,z}=e.point,r=roomAt(s.floor,x,z)
  if(r)select(r.id)
 }
 const elev=levelBy[s.floor].elevation
 const material=s.walk?data.material.indoor:data.material.plan
 return <>
  <group dispose={null} onClick={s.walk?undefined:pick}>
   {groups.map(g=>s.walk&&g.cells?<group key={g.id+'-cells'}>{g.cells.map((geometry,i)=>
    <mesh key={i} material={material} geometry={geometry}/>)}</group>:
    <mesh key={g.id} material={material} geometry={g.geometry} position-y={levelOffset(g.level,s.mode)}
     castShadow={!s.walk&&g.level!=='Site'&&g.layer!=='Drops'} receiveShadow={!s.walk}/>)}
  </group>
  <Portals groups={groups} walk={s.walk}/>
  {s.walk&&<mesh geometry={data.boards.geometry} material={data.boards.material} dispose={null}/>}
  {s.mode==='floor'&&!s.walk&&<mesh rotation-x={-Math.PI/2} position={[34,elev-.35,-10]} receiveShadow>
   <planeGeometry args={[270,230]}/><shadowMaterial transparent opacity={.16}/>
  </mesh>}
  {target&&!s.walk&&(room?<group position={target.position}>
    <mesh position-y={.126} rotation-x={-Math.PI/2}><planeGeometry args={[room.width-.08,room.depth-.08]}/><meshBasicMaterial color="#1dd5ac" opacity={.22} transparent depthWrite={false}/></mesh>
    {[-1,1].flatMap(q=>[[q*room.width/2,0,.06,room.depth],[0,q*room.depth/2,room.width,.06]]).map(([x,z,w,d],i)=>
      <mesh key={i} position={[x,.18,z]}><boxGeometry args={[w,.08,d]}/><meshBasicMaterial color="#008764" depthTest={false} transparent opacity={.92}/></mesh>)}
   </group>:<mesh position={target.position}><sphereGeometry args={[.28,20,12]}/><meshBasicMaterial color={systems[target.color][1]} transparent opacity={.21} depthTest={false}/></mesh>)}
 </>
}

function Navigation({s,api,labels,compass,geo}){
 const {camera,gl,invalidate,size,setDpr}=useThree()
 const state=useRef({keys:new Set(),drag:null,fly:null,controls:null})
 const {walk,mode,floor,top,target,reset}=s
 const aspect=size.width/Math.max(size.height,1)
 useLayoutEffect(()=>{
  const n=state.current,dom=gl.domElement
  const controls=n.controls=new OrbitControls(camera,dom)
  controls.enableDamping=false
  controls.minDistance=.48;controls.maxDistance=590
  controls.maxPolarAngle=Math.PI*.495;controls.zoomSpeed=1.2
  controls.screenSpacePanning=true
  controls.addEventListener('change',invalidate)
  controls.addEventListener('start',()=>{n.fly=null})
  api.current={...api.current,
   pause(){n.guide=null;n.keys.clear();api.current?.stopGuide?.();invalidate()},
   zoom(scale){
    const vector=camera.position.clone().sub(controls.target)
    vector.setLength(THREE.MathUtils.clamp(vector.length()*scale,.5,585))
    camera.position.copy(controls.target).add(vector);controls.update();invalidate()
   },
   move(key,down){if(down)n.keys.add(key);else n.keys.delete(key);invalidate()},
   north(){const offset=camera.position.clone().sub(controls.target)
    offset.set(0,offset.y,Math.hypot(offset.x,offset.z));camera.position.copy(controls.target).add(offset);controls.update();invalidate()}
  }
  const down=e=>{if(controls.enabled)return;if(n.guide)api.current.pause();n.drag=[e.clientX,e.clientY];dom.setPointerCapture(e.pointerId)}
  const move=e=>{
   if(controls.enabled||!n.drag)return
   camera.rotation.y-=(e.clientX-n.drag[0])*.004
   camera.rotation.x=THREE.MathUtils.clamp(camera.rotation.x-(e.clientY-n.drag[1])*.004,-1.42,1.42)
   n.drag=[e.clientX,e.clientY];invalidate()
  }
  const up=()=>{n.drag=null;invalidate()}
  const key=e=>{
   if(e.target.tagName==='INPUT'||e.ctrlKey||e.metaKey||e.altKey)return
   const action={ArrowUp:'w',ArrowDown:'s',ArrowLeft:'a',ArrowRight:'d'}[e.key]||e.key.toLowerCase()
   if(['w','s','a','d'].includes(action)){
    if(!controls.enabled)e.preventDefault()
    api.current?.move(action,e.type==='keydown')
   }
  }
  const blur=()=>{n.keys.clear();up()}
  dom.addEventListener('pointerdown',down);dom.addEventListener('pointermove',move);dom.addEventListener('lostpointercapture',up)
  window.addEventListener('keydown',key);window.addEventListener('keyup',key);window.addEventListener('blur',blur)
  return ()=>{
   controls.dispose()
   dom.removeEventListener('pointerdown',down);dom.removeEventListener('pointermove',move);dom.removeEventListener('lostpointercapture',up)
   window.removeEventListener('keydown',key);window.removeEventListener('keyup',key);window.removeEventListener('blur',blur)
  }
 },[camera,gl])
 useLayoutEffect(()=>{
  const n=state.current,ctrl=n.controls
  if(walk&&n.walking&&n.reset===reset){invalidate();return}
  n.reset=reset
  const {p,aim}=frameFor(s,aspect)
  n.keys.clear();n.drag=null;n.fly=null;ctrl.enabled=!walk
  camera.fov=walk?71:30;camera.far=walk?48:920;camera.updateProjectionMatrix()
  if(walk){
   placeWalker(n,s,geo,camera,p,aim)
  }else if(!n.active||n.walking||n.aspect!==aspect||matchMedia('(prefers-reduced-motion: reduce)').matches){
   ctrl.target.copy(aim);camera.position.copy(p);ctrl.update()
  }else{
   n.fly={p,aim,from:camera.position.clone(),at:ctrl.target.clone(),start:performance.now()}
  }
  n.walking=walk;n.active=true;n.aspect=aspect;invalidate()
 },[walk,mode,floor,target,aspect,reset,top])
 useLayoutEffect(()=>{invalidate()},[labels,s])
 const tmp=new THREE.Vector3()
 useFrame((_,dt)=>{
  const n=state.current,c=n.controls,q=n.fly
  if(q){
   const k=Math.min(1,(performance.now()-q.start)/580),t=1-(1-k)**3
   c.target.lerpVectors(q.at,q.aim,t);camera.position.lerpVectors(q.from,q.p,t)
   c.update();if(k===1)n.fly=null;else invalidate()
  }
  if(walk)moveWalker(n,geo,camera,dt,api,gl,invalidate)
  // Reduce resolution only while moving on a slow renderer. Restore fine
  // textures and signs immediately on stopping or returning to the plan.
  const moving=walk&&(n.guide||n.keys.size||n.drag)
  n.slow=moving&&dt>.075?(n.slow||0)+1:0
  if(n.slow>=2&&!n.lowRes){
   n.lowRes=true
   setDpr(dt>.14?.55:.85)
  }else if(!moving&&n.lowRes){
   n.lowRes=false
   setDpr(Math.min(window.devicePixelRatio,1.65))
   invalidate()
  }
  if(!c)return
  if(compass.current)compass.current.style.transform='rotate('+((walk?camera.rotation.y:c.getAzimuthalAngle())*180/Math.PI)+'deg)'
  camera.updateMatrixWorld()
  const taken=[]
  const width=size.width,height=size.height
  for(const label of labels){
   const el=label.el
   if(!el)continue
   tmp.fromArray(label.pos).project(camera)
   const x=(tmp.x+1)*.5*width,y=(1-tmp.y)*.5*height
   const w=el.offsetWidth||86,h=el.offsetHeight||32
   const x0=x-w/2-4,y0=y-h-25,x1=x+w/2+4,y1=y+2
   const hide=tmp.z<-1||tmp.z>1||x0<(width<600?6:70)||x1>width-10||y0<8||y1>height-69||
     (width<600&&!s.target&&y0<147&&x0<268)||
     (x1>width-78&&y0<64)||(x1>width-78&&y1>height-204)||
     (y0<91&&x0<(width<600?180:270))||
     taken.some(([a,b,r,d])=>x0<r&&x1>a&&y0<d&&y1>b)
   if(!hide){taken.push([x0,y0,x1,y1]);el.style.transform='translate3d('+Math.round(x-w/2)+'px,'+Math.round(y-h-19)+'px,0)'}
   el.style.visibility=hide?'hidden':'visible'
  }
 })
 return null
}
function makeLabels(data,s){
 const labels=[]
 if(s.walk)return labels
 const add=(item,pos,text,pri)=>labels.push({item,pos,text,pri:item.id===s.target?200:pri})
 if(s.mode!=='floor'){
  if(s.labels)for(const l of data.floors){
   const h=l.elevation+levelOffset(l.id,s.mode)
   if(s.mode==='stack')add(l,l.id==='GT'?[47,h+2,10]:[7,h+1.1,-6],l.name,100)
   else if(l.id==='GT')add(l,[47,3,11],'Gatehouse',98)
   else if(l.id==='R')add(l,[50,17.5,-14],'Rooftop',99)
   else if(l.id==='G')add(l,[55,4,0],'Main entrance',100)
  }
 }else{
  if(s.labels&&!s.target&&!s.pins)for(const core of data.nav.cores){
   if(!core.levels.includes(s.floor))continue
   const east=core.key==='east'
   const title=east?'East stair':'West stair'
   add({id:'stair-'+core.key,name:title,stair:core.key},[east?47.65:1.68,levelBy[s.floor].elevation+1.37,east?-16.31:-16.48],title,102)
  }
  if(s.labels)for(const id of levelBy[s.floor].roomIds){
   const r=roomBy[id],p=[...r.position]
   p[1]+=s.floor==='R'?3.5:.56
   add(r,p,r.code.startsWith('U')?r.code:r.name,r.id==='G-Z16'?101:r.priority)
  }
  for(const a of data.devices){
   if(a.floor!==s.floor||!s.layers[a.color]||!(s.pins||a.roomId===s.target||a.id===s.target))continue
   add(a,a.position,s.target===a.id?a.id:'',s.pins?110:103)
  }
 }
 return labels.sort((a,b)=>b.pri-a.pri)
}
export default function Viewport({data,s,select,api,compass,openStair}){
 const labels=useMemo(()=>makeLabels(data,s),[s.floor,s.labels,s.mode,s.target,s.walk,s.pins,s.layers])
 return <>
  <Canvas frameloop="demand" dpr={[1,1.65]} shadows="soft" flat gl={{antialias:true,alpha:true,powerPreference:'high-performance'}}
   camera={{position:[30,65,60],near:.04,far:920,fov:30}}>
   {s.walk&&<fog attach="fog" args={['#e5eae6',27,48]}/>}
   <hemisphereLight args={['#fff6e7','#e0e7f4',1.47]}/>
   <directionalLight position={[-15,75,34]} intensity={1.72} color="#fff4de" castShadow={!s.walk}
    shadow-mapSize={[2048,2048]} shadow-camera-left={-92} shadow-camera-right={92}
    shadow-camera-top={75} shadow-camera-bottom={-75} shadow-camera-near={.2}
    shadow-camera-far={230} shadow-bias={-.00027} shadow-normalBias={.047}/>
   <directionalLight position={[4,4,-6]} color="#d2e6ff" intensity={.68}/>
   <LayerMeshes data={data} s={s} select={select}/>
   <Navigation geo={data.nav} s={s} api={api} labels={labels} compass={compass}/>
  </Canvas>
  <div className="labels">{labels.map(l=>{
   const i=l.item,Icon=i.stair?StairIcon:icon(i)
   return <button key={i.id} ref={el=>l.el=el} className={'tag '+(i.stair?'stairtag ':'')+(i.color?'device ':'')+(s.target===i.id?'on':'')}
    aria-label={i.type?i.id+' '+i.type:l.text} style={i.color?{'--pin':systems[i.color][1]}:{}} title={i.type?i.id+' • '+i.type:i.name}
    onClick={()=>i.stair?openStair(i.stair):select(i.id)}><Icon size={14} strokeWidth={2.2}/>{l.text}</button>
  })}</div>
 </>
}
