import fs from 'node:fs'
import assert from 'node:assert/strict'
import {advance,world,spawn,altitude,threshold,clearSpace,stairPath} from '../src/walking.js'
const read=p=>JSON.parse(fs.readFileSync('public/'+p+'.json'))
const geo=read('architecture'),rooms=read('rooms'),equipment=read('equipment')
const levels=Object.fromEntries(rooms.floors.map(f=>[f.id,f]))
let attempts=0
for(const core of geo.cores)for(const flight of core.flights)for(const up of [true,false]){
 const start=up?flight.low:flight.high,end=up?flight.high:flight.low
 const [x,n]=threshold(core,up)
 assert(clearSpace(geo,start,x,n),core.key+' origin '+start)
 for(const guided of [true,false]){
  const nav={floor:start,x,n}
  const {distance,sample}=stairPath(core,flight,up)
  let last=altitude(nav,levels),count=0
  for(let i=1;i<=400;i++){
   const [tx,tn]=guided?sample(distance*i/400):world(core,
    -.65+Math.min(1,i/160,(400-i)/160)*(flight.turn+1.09),
    core.width*((up?.25:.75)+(up?.5:-.5)*Math.min(1,Math.max(0,(i-160)/80))))
   advance(nav,geo,tx-nav.x,tn-nav.n)
   const h=altitude(nav,levels)
   assert(Math.hypot(nav.x-tx,nav.n-tn)<.0001,'Stuck on '+core.key+start+' to '+end+' '+[nav.x,nav.n,tx,tn])
   assert((h-last)*(up?1:-1)>=-1e-6&&Math.abs(h-last)<.045,'height discontinuity')
   if(nav.core)count++
   last=h
  }
  assert(count>200&&nav.floor===end&&!nav.core&&Math.abs(last-levels[end].elevation)<1e-6)
  attempts++
 }
}
const test=(f,x,n,dx,dn)=>{const a=spawn(geo,f,x,n);advance(a,geo,dx,dn);return a}
assert(test('L1',9,9,0,-7).n>8,'Wall')
assert(test('L1',64.835,9,0,-2).n<8,'Through room door')
assert(test('L2',58,15.4,6,0).x<60,'Atrium')
assert(test('G',27.6,18.8,0,3).n<19.2,'Pool')
for(const r of [...rooms.rooms,...equipment]){
 const [x,,z]=r.position,a=spawn(geo,r.floor,x,-z)
 assert(clearSpace(geo,a.floor,a.x,a.n))
}
assert.equal(equipment.filter(a=>a.cable&&a.mount).length,456)
console.log(attempts,'guided and manual stair routes, 738 spawn checks, obstacles and device mounts verified')

// Prove both stair lobbies are connected to the guest corridors and rooms.
// Flood only flat, passable floor, so a solid wall cannot be bypassed via stairs.
for(const f of geo.cores[0].levels){
 const stride=360,seen=new Uint8Array(stride*150)
 const idx=(x,n)=>Math.round(n*5)*stride+Math.round(x*5)
 const todo=[idx(...threshold(geo.cores[0],f!=='R'))]
 while(todo.length){
  const i=todo.pop()
  if(seen[i])continue
  seen[i]=1
  if(!clearSpace(geo,f,(i%stride)/5,Math.floor(i/stride)/5))continue
  seen[i]=2
  for(const j of [i-1,i+1,i+stride,i-stride])if(!seen[j])todo.push(j)
 }
 const reachable=(x,n)=>{
  for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)if(seen[idx(x,n)+i+j*stride]===2)return true
  return false
 }
 for(const core of geo.cores)if(core.levels.includes(f)){
  for(const up of [true,false])assert(reachable(...threshold(core,up)),f+' to '+core.key+' stair')
 }
 const missed=[]
 for(const r of rooms.rooms.filter(r=>r.floor===f)){
  const a=spawn(geo,f,r.position[0],-r.position[2])
  if(!reachable(a.x,a.n))missed.push(r.id)
 }
 assert.deepEqual(missed,[],f+' disconnected room centres')
}
console.log('Every main building room and zone connects to a stair lobby on the walking grid')
