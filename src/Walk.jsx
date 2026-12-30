import React,{useRef,useLayoutEffect} from 'react'
import {useFrame,useThree} from '@react-three/fiber'
import {ArrowUpRight,ArrowDownRight,Footprints,X,Pause} from 'lucide-react'
import {EYE,spawn,advance,altitude,stairProgress,connection,threshold,stairPath,local} from './walking'
import {levelBy,roomAt} from './model'
import {Vector3} from 'three'

export function StairIcon({size=19}){
 return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M2 21h5v-5h5v-5h5V6h5M3 13l9-10M5 3h7v7"/></svg>
}
export function StairPanel({floor,nav,start,close,preferred}){
 const list=nav.cores.filter(c=>c.levels.includes(floor)).sort((a,b)=>(a.key===preferred?-1:b.key===preferred?1:0))
 return <section className="popover stairsheet">
  <div className="spread"><h3>Take the stairs</h3><button aria-label="Close stairs" className="btn" onClick={close}><X/></button></div>
  <p>Choose a guided climb or start at the landing to walk the steps yourself.</p>
  {list.map(c=><div className="stair-card" key={c.key}>
   <strong><StairIcon size={17}/>{c.key==='east'?'East stair':'West stair'}</strong>
   {[true,false].map(up=>{
    const fl=connection(c,floor,up)
    if(!fl)return null
    const I=up?ArrowUpRight:ArrowDownRight
    return <button className="route" key={String(up)} onClick={()=>start(c.key,up,true)}><I size={17}/>{up?'Up to ':'Down to '}{levelBy[up?fl.high:fl.low].name}<small>{fl.up+fl.back} steps</small></button>
   })}
   <button className="manual" onClick={()=>start(c.key,!!connection(c,floor,true),false)}><Footprints size={16}/>Walk from landing</button>
  </div>)}
 </section>
}
export function placeWalker(n,s,geo,camera,p,aim){
 const request=s.stair
 n.guide=null
 if(request){
  const c=geo.cores.find(c=>c.key===request.key)
  const flight=connection(c,s.floor,request.up)
  const [x,y]=threshold(c,request.up)
  n.walker={x,n:y,floor:s.floor}
  p.set(x,levelBy[s.floor].elevation+EYE,-y)
  aim.copy(p);aim[c.key==='east'?'x':'z']-=1
  aim.y+=request.up?.075:-.45
  if(request.guided)n.guide={path:stairPath(c,flight,request.up),travel:0,up:request.up,core:c.key}
 }else{
  const a=spawn(geo,s.floor,p.x,-p.z)
  n.walker=a
  p.set(a.x,altitude(a,levelBy)+EYE,-a.n)
  if(aim.distanceTo(p)<.32)aim.z-=1.5
 }
 camera.rotation.order='YXZ';camera.position.copy(p);camera.lookAt(aim)
 n.marker=null
}

export function moveWalker(n,geo,camera,dt,api,gl,invalidate){
 const a=n.walker
 if(!a)return
 const {keys}=n
 const old=a.floor
 const elapsed=Math.min(.1,dt)
 if(keys.size&&n.guide){n.guide=null;api.current?.stopGuide?.()}
 if(n.guide){
  const g=n.guide
  g.travel=Math.min(g.path.distance,g.travel+Math.min(dt,.23)*1.34)
  const [x,y]=g.path.sample(g.travel)
  advance(a,geo,x-a.x,y-a.n)
  const [fx,fy]=g.path.sample(g.travel+.66)
  const [bx,by]=g.path.sample(Math.max(g.travel-.37,0))
  camera.rotation.y=Math.atan2(bx-fx,fy-by)
  // Round off the last step facing the exit from the lift lobby.
  const t=Math.max(0,1-(g.path.distance-g.travel)/.87)
  const turn=t*t*(3-2*t)
  camera.rotation.y+=turn*(g.core==='east'?-1.71:1.30)
  const pitch=g.up?.048:-.53
  camera.rotation.x+=(pitch*(1-turn)-.1*turn-camera.rotation.x)*Math.min(elapsed*6,1)
  if(g.travel===g.path.distance){
   n.guide=null;api.current?.stopGuide?.()
   camera.rotation.x=-.1
  }
  invalidate()
 }else if(keys.size){
  const key=k=>keys.has(k)?1:0
  const w=key('w')-key('s'),r=key('d')-key('a')
  const speed=(a.core?1.23:1.74)*elapsed/Math.max(1,Math.hypot(w,r))
  const sin=Math.sin(camera.rotation.y),cos=Math.cos(camera.rotation.y)
  advance(a,geo,(r*cos-w*sin)*speed,(w*cos+r*sin)*speed)
  invalidate()
 }
 camera.position.set(a.x,altitude(a,levelBy)+EYE,-a.n)
 if(old!==a.floor)api.current?.onFloor?.(a.floor)
 const marker=[a.x,a.n,camera.rotation.y].join(',')
 if(marker!==n.marker){
  const name=a.core?stairProgress(a,levelBy):roomAt(a.floor,a.x,-a.n)?.name||levelBy[a.floor].name
  const ds=gl.domElement.dataset
  ds.eye=camera.position.toArray().map(v=>v.toFixed(2)).join(',')
  ds.level=a.floor;ds.stair=a.core?.key||''
  api.current?.onLocation?.(name,a,camera.rotation.y)
  n.marker=marker
 }
}

// Each leaf and its hardware travel as a unit. The approach zone opens the
// portal before reaching it and remains open until the visitor clears it.
export function Portals({groups,walk}){
 const {invalidate}=useThree()
 const doors=groups.filter(g=>g.leaves)
 useFrame(({camera},dt)=>{
  for(const g of doors){
   const {doors,coords,closed,step,factors}=g.leaves
   let change=false
   for(let i=0;i<doors.length;i++){
    const [x,y,along,w]=doors[i]
    const d=Math.hypot(x-camera.position.x,y+camera.position.z)
    const desired=walk&&Math.abs(levelBy[g.level].elevation+EYE-camera.position.y)<1.3&&d<1.68?1:0
    const prev=factors[i]
    if(prev===desired)continue
    const val=factors[i]=prev+Math.sign(desired-prev)*Math.min(Math.abs(desired-prev),dt*4.7)
    // Retract into the jamb and taper the last few millimetres.
    const axis=along?0:2,centre=along?x:-y
    for(let j=step*i*3;j<step*(i+1)*3;j+=3){
     coords.array[j+axis]=closed[j+axis]*(1-val)+(centre-w*.5)*val
    }
    change=true
    if(val!==desired)invalidate()
   }
   if(change)coords.needsUpdate=true
  }
 })
 return null
}
export function drawLocator(canvas,geo,a,yaw){
 if(!canvas)return
 const ctx=canvas.getContext('2d'),f=a.floor
 const width=canvas.width,height=canvas.height
 ctx.clearRect(0,0,width,height)
 ctx.fillStyle='#eff2ed';ctx.fillRect(0,0,width,height)
 const k=f==='GT'?14:4.5,dx=f==='GT'?-570:16,dy=f==='GT'?-68:146
 function rect(x,y,X,Y,color){
  ctx.fillStyle=color;ctx.fillRect(dx+x*k,dy-Y*k,Math.max((X-x)*k,1.6),Math.max((Y-y)*k,1.6))
 }
 if(f==='GT')rect(45,-15,61,-7,'white')
 else{
  if(f!=='R')rect(0,0,45,18,'white')
  rect(45,0,67.5,28,'white')
 }
 for(const [x,y,X,Y,kind] of geo.levels[f].blocks){
  rect(x,y,X,Y,kind==='wall'?'#6c827a':'#cfdbd6')
 }
 for(const c of geo.cores.filter(c=>c.levels.includes(f))){
  rect(c.x-(c.key==='east'?c.length:c.width),c.n,c.x,c.n+(c.key==='east'?c.width:c.length),'#d79547')
 }
 ctx.save();ctx.translate(dx+a.x*k,dy-a.n*k);ctx.rotate(-yaw)
 ctx.fillStyle='#0a7256';ctx.strokeStyle='#fff';ctx.lineWidth=2.4;ctx.beginPath()
 ctx.moveTo(0,-14);ctx.lineTo(9,10);ctx.lineTo(0,6);ctx.lineTo(-9,10);ctx.closePath();ctx.fill();ctx.stroke();ctx.restore()
}
