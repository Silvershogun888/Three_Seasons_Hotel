// Horizontal world coordinates are east (x) and north (n, or -Three.js z).
// Both the generated treads and camera use the same flight dimensions.
export const EYE = 1.64
const margin = .18
const clamp = (n,a,b) => Math.max(a,Math.min(b,n))
export function world(core,d,t) {
 return core.key==='east' ? [core.x-d,core.n+t] : [core.x-t,core.n+d]
}
export function local(core,x,n) {
 return core.key==='east' ? [core.x-x,n-core.n] : [n-core.n,core.x-x]
}
export function connection(core,floor,up) {
 return core.flights.find(flight=>(up ? flight.low : flight.high)===floor)
}
export function threshold(core,up) {
 return world(core,-.65,core.width*(up?.25:.75))
}
function withinLevel(f,x,n) {
 if(f==='GT')return x>45.25&&x<60.78&&n> -14.32&&n< -7.7
 if(x<.34||x>67.16||n<.33||n>27.68)return false
 if(f==='R')return x>45.34
 if(n<17.68||x>45.35)return true
 if(f==='G')return x>=37.29||x>22.24&&n<24.71
 return false
}
function inShaft(geo,f,x,n) {
 for(const core of geo.cores){
  if(!core.levels.includes(f))continue
  const [d,t]=local(core,x,n)
  if(d>=0&&d<=core.length+.14&&t>=-.13&&t<=core.width+.13)return core
 }
}
export function clearSpace(geo,f,x,n) {
 if(!withinLevel(f,x,n)||inShaft(geo,f,x,n))return false
 for(const [x0,n0,x1,n1] of geo.levels[f].blocks){
  if(x>x0-margin&&x<x1+margin&&n>n0-margin&&n<n1+margin)return false
 }
 return true
}
export function spawn(geo,f,x,n) {
 if(clearSpace(geo,f,x,n))return {floor:f,x,n}
 // Use the closest clear floor beside the selected furnishing or device.
 for(let r=.14;r<7;r+=.14)for(let i=0;i<36;i++){
  const a=i*Math.PI/18,X=x+Math.sin(a)*r,N=n-Math.cos(a)*r
  if(clearSpace(geo,f,X,N))return {floor:f,x:X,n:N}
 }
 throw Error('No clear walking position on '+f)
}
export function altitude(nav,levels) {
 if(!nav.core){
  const stage=nav.floor==='L3'&&nav.x>=5.8&&nav.x<=10.65&&Math.abs(nav.n-9)<6.5
  return levels[nav.floor].elevation+(stage?clamp((10.65-nav.x)*1.1,0,.52):0)
 }
 const [d,t]=local(nav.core,nav.x,nav.n)
 const a=nav.flight,back=t>=nav.core.width/2
 // Follow the pitch line at eye height, with a flat turning zone on both sides.
 const steps=back?a.back:a.up
 const frac=clamp(d/((steps-1)*a.going),0,1)
 return levels[back?a.high:a.low].elevation+(back?-1:1)*a.riser*steps*frac
}
function attempt(nav,geo,x,n) {
 const core=nav.core||inShaft(geo,nav.floor,x,n)
 if(!core){
  if(!clearSpace(geo,nav.floor,x,n))return false
 }else{
  const [d,t]=local(core,x,n),[old,side]=local(core,nav.x,nav.n)
  const mid=core.width/2
  if(!nav.core){
   if(old>0||Math.abs(t-mid)<.17||t<.19||t>core.width-.19)return false
   const flight=connection(core,nav.floor,t<mid)
   if(!flight)return false
   nav.core=core;nav.flight=flight
  }
  if(d<0){
   const floor=t<mid?nav.flight.low:nav.flight.high
   if(!clearSpace(geo,floor,x,n))return false
   nav.floor=floor;nav.core=null;nav.flight=null
  }else{
   if(d>core.length-.2||t<.19||t>core.width-.19)return false
   if(d<nav.flight.turn+.17&&(Math.abs(t-mid)<.165||(side-mid)*(t-mid)<0))return false
  }
 }
 nav.x=x;nav.n=n
 return true
}
export function advance(nav,geo,dx,dn) {
 // Small, axis-separated steps prevent crossing partitions at low frame rates.
 const count=Math.max(1,Math.ceil(Math.max(Math.abs(dx),Math.abs(dn))/.045))
 for(let i=0;i<count;i++){
  if(dx)attempt(nav,geo,nav.x+dx/count,nav.n)
  if(dn)attempt(nav,geo,nav.x,nav.n+dn/count)
 }
}
export function stairPath(core,flight,up){
 const q=core.width/4
 const turn=(core.length+flight.turn)/2
 const path=[[-.65,q],[turn-.28,q],[turn,q+.28],[turn,3*q-.28],[turn-.28,3*q],[-.65,3*q]]
 const points=(up?path:path.reverse()).map(([d,t])=>world(core,d,t))
 const stops=[0]
 for(let i=1;i<points.length;i++){
  stops.push(stops[i-1]+Math.hypot(points[i][0]-points[i-1][0],points[i][1]-points[i-1][1]))
 }
 const distance=stops.at(-1)
 function sample(at){
  let i=1
  while(i<stops.length-1&&at>stops[i])i++
  const k=(Math.min(at,distance)-stops[i-1])/(stops[i]-stops[i-1])
  return points[i-1].map((p,j)=>p+(points[i][j]-p)*k)
 }
 return {sample,distance,stops}
}
export function stairProgress(nav,levels) {
 if(!nav.core)return ''
 const {core,flight}=nav
 const progress=(altitude(nav,levels)-levels[flight.low].elevation)/(levels[flight.high].elevation-levels[flight.low].elevation)
 const [d]=local(core,nav.x,nav.n)
 return core.key.toUpperCase()+'   /   '+flight.low+' – '+flight.high+'   ·   '+(d>=flight.turn?'Landing':Math.round(progress*(flight.up+flight.back))+' of '+(flight.up+flight.back))
}
