import React,{useEffect,useMemo,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/manrope'
import {Layers,Box,BoxSelect,Search,ArrowUpRight,BookOpen,SlidersHorizontal, X, Minus, Plus, Scan, Rotate3D, Footprints, CircleHelp, Mouse, Move, ChevronRight, ChevronLeft, ChevronUp, ChevronDown, Check, ArrowLeft, Building2, MapPin, Tag,LocateFixed, Cable, ArrowUp,ArrowDown, Eye, Crosshair,LayoutGrid,SquareStack, Map, CircleDot, LandPlot, Network, PanelsTopLeft, ShieldCheck, Monitor, DoorOpen, Server, Radio, Video, KeyRound, Maximize2} from 'lucide-react'
import {StairPanel,StairIcon,drawLocator} from './Walk'
import Viewport,{icon} from './Viewport'
import {assetBy,levelBy,roomBy,readModel,short,systems,url} from './model'
import './style.css'
const defaults={...Object.fromEntries(Object.keys(systems).map(k=>[k,true])),trays:false,drops:false}
const initial={floor:'G',mode:'floor',labels:true,pins:false,walk:false,target:null,top:false,layers:defaults,reset:0}
function Mark(){
 return <svg viewBox="0 0 43 43" width="42" height="42" aria-hidden="true">
 <rect width="43" height="43" rx="13" fill="#125846"/>
 <path d="M21 34C10 34 7 26 7 17c10 2 13 6 14 17" fill="#b9e69e"/>
 <path d="M23 33c.2-10 5-16 13-19 0 10-4 17-13 19" fill="#f0c67c"/>
 <path d="M21 24c-4-4-7-10 1-19 6 8 4 14-1 19" fill="#f9fff5"/></svg>
}
function Button({label,active,children,...props}){
 return <button aria-label={label} title={label} className={'btn '+(active?'active':'')} {...props}>{children}</button>
}
function Guide({page=21,children}){
 return <a className="guide" href={url('guide.pdf#page='+page)} target="_blank" rel="noreferrer" title="Open the hotel visual guide"><BookOpen size={17}/><span>{children||'Visual guide'}</span><ArrowUpRight size={14}/></a>
}
function Panel({s,patch,close,kind}){
 const toggle=k=>patch({layers:{...s.layers,[k]:!s.layers[k]}})
 function row(k,name,col,flag=false){
  const yes=flag?s[k]:s.layers[k]
  return <button className="toggle" role="switch" aria-checked={yes} onClick={()=>flag?patch({[k]:!yes}):toggle(k)} key={k}>
   {col&&<i style={{background:col}}/>}<span>{name}</span><b className={yes?'yes':''}/></button>
 }
 return <section className="popover">
  <div className="spread"><h3>{kind==='layers'?'Map layers':'Explore the hotel'}</h3><Button label="Close panel" onClick={close}><X/></Button></div>
  {kind==='layers'?<>
   {row('labels','Room labels',null,true)}
   {s.mode==='floor'&&row('pins','Equipment pins',null,true)}
   {row('trays',s.mode==='building'?'Trays and backbone':'Cable trays','#00bdd2')}
   {row('drops','Individual drops','#00bdd2')}
   <h4>Equipment systems</h4>
   {Object.entries(systems).map(([k,[name,c]])=>row(k,name,c))}
   <button className="textbtn" onClick={()=>patch({layers:defaults,labels:true,pins:false})}>Restore defaults</button>
  </>:<>
   <p><strong>Orbit and zoom</strong> Drag the model to rotate. Scroll or pinch to zoom. Right-drag or use two fingers to pan.</p>
   <p><strong>Find a space</strong> Choose a floor, click a room or press <kbd>/</kbd> to search. A room opens its equipment list.</p>
   <p><strong>Walk through</strong> Move with WASD, arrows or the pad and drag to look. Doors open on approach. Escape returns to the plan.</p>
   <p><strong>Change levels</strong> Choose Stairs or a stair label. Follow a guided route or walk on the treads. At the landing, turn around the centre rail. Drag or press a movement key to take over.</p>
   <p><strong>Inspect connections</strong> Open Layers to show trays, drops or equipment pins. Building view includes the fibre backbone. Positions and routes are proposed.</p>
   <Guide/>
  </>}
 </section>
}
function SearchDialog({data,close,select,s}){
 const [q,setQ]=useState(''),[cursor,setCursor]=useState(0)
 const list=useRef(null)
 const results=useMemo(()=>{
  const a=q.trim().toLowerCase()
  const pool=[...data.floors,...data.rooms,...data.devices]
  if(!a)return [roomBy['G-Z01'],roomBy['G-Z16'],roomBy['G-Z17'],roomBy['L1-U01'],roomBy['L3-Z13'],assetBy['CORE-A']]
  return pool.map(r=>{
   const id=r.id.toLowerCase(),name=(r.name||r.type||'').toLowerCase()
   const str=[id,name,r.room,r.roomId,r.rack,r.port,r.panel,r.vlan?'VLAN '+r.vlan:'',levelBy[r.floor]?.name,r.sourceName].join(' ').toLowerCase()
   return [r,(id===a||name===a?90:id.startsWith(a)||name.startsWith(a)?45:0)+(r.floor===s.floor?6:0)+(r.name?4:0),str]
  }).filter(([,score,str])=>a.split(/\s+/).every(t=>str.includes(t))).sort((a,b)=>b[1]-a[1]).map(([r])=>r)
 },[q])
 function key(e){
  if(e.key==='Enter'&&results[cursor])select(results[cursor].id)
  if(['ArrowDown','ArrowUp'].includes(e.key)){
   e.preventDefault()
   const pos=Math.max(0,Math.min(results.length-1,cursor+(e.key==='ArrowDown'?1:-1)))
   setCursor(pos);list.current?.children[pos]?.scrollIntoView({block:'nearest'})
  }
 }
 return <div className="veil" onMouseDown={close}><section className="searchbox" role="dialog" aria-label="Search the hotel" onMouseDown={e=>e.stopPropagation()}>
  <div className="field"><Search/><input autoFocus type="search" value={q} onChange={e=>{setQ(e.target.value);setCursor(0)}} onKeyDown={key} placeholder="Search rooms, equipment, VLANs or ports"/><Button label="Close search" onClick={close}><X/></Button></div>
  <h4>{!q?'Quick access':results.length+' results'}</h4>
  <div className="matches" ref={list}>{results.map((r,i)=>{
   const Icon=icon(r)
   return <button key={r.id} className={cursor===i?'chosen':''} onClick={()=>select(r.id)}>
   <Icon size={18}/><div><b>{r.name||r.type}</b><small>{levelBy[r.floor]?.name||r.description} · {r.id}</small></div><ChevronRight size={16}/></button>
  })}{!results.length&&<p>Try “Reception”, “L1-U01” or “Camera”.</p>}</div>
 </section></div>
}
function Inspector({s,select,close,walk}){
 const a=assetBy[s.target],r=roomBy[a?.roomId||s.target]
 if(!r)return null
 const Icon=icon(a||r)
 const list=r.assetIds.map(k=>assetBy[k])
 const page=r.id==='G-Z16'?13:r.id==='G-Z17'?14:levelBy[r.floor].guidePage
 const up=a?.port?.split(':')[0]
 return <aside className="inspect">
  <div className="spread"><button className="back" onClick={()=>a?select(r.id):close()}><ArrowLeft size={16}/>{a?r.name:levelBy[r.floor].name}</button><Button label="Close details" onClick={close}><X/></Button></div>
  <div className="boxicon" style={{color:a?systems[a.color][1]:undefined}}><Icon size={23}/></div>
  <h2>{a?.type||r.name}</h2>
  <div className="meta">{s.target} <span>·</span> {a?'Proposed':r.category}</div>
  <div className="act"><button className="primary" onClick={()=>walk()}><Footprints size={16}/>Walk here</button><Button label="Refocus" onClick={()=>select(s.target)}><Crosshair/></Button></div>
  {a?<><h4>Equipment details</h4>
   {Object.entries({'Location':a.room,'System':systems[a.color][0],Mount:a.mount,Rack:a.rack,'Rack unit':a.rackUnit,Panel:a.panel,'Switch port':a.port,Cable:a.cable,VLAN:a.vlan,Mode:a.mode,PoE:a.watts!=null?a.watts+' W':null,Connection:a.connection}).map(([k,v])=>v&&<div className="property" key={k}><span>{k}</span><b>{v}</b></div>)}
   {assetBy[up]&&<button className="textbtn" onClick={()=>select(up)}>Locate {up} <ChevronRight size={14}/></button>}
  </>:<>
   <h4>Equipment · {list.length}</h4>
   {list.map(v=>{const Symbol=icon(v);return <button className="equipment" key={v.id} onClick={()=>select(v.id)}>
    <Symbol size={17} style={{color:systems[v.color][1]}}/><div>{v.type}<small>{v.id}</small></div><ChevronRight size={15}/></button>})}
  </>}
  <Guide page={page}>Guide · page {page}</Guide>
 </aside>
}
function Explorer({data}){
 const [s,set]=useState(initial),[dialog,setDialog]=useState('')
 const api=useRef({}),compass=useRef()
 const locationTitle=useRef(),locator=useRef()
 const [preferred,prefer]=useState('east')
 const openStair=key=>{prefer(key);setDialog('stairs')}
 const start=(key,up,guided)=>{
  patch({mode:'floor',walk:true,top:false,target:null,stair:{key,up,guided},reset:s.reset+1});close()
 }
 useEffect(()=>{
  api.current??={}
  api.current.onLocation=(name,pose,yaw)=>{
   if(locationTitle.current&&locationTitle.current.textContent!==name)locationTitle.current.textContent=name
   drawLocator(locator.current,data.nav,pose,yaw)
  }
  api.current.onFloor=floor=>set(v=>({...v,floor,target:null}))
  api.current.stopGuide=()=>set(v=>({...v,stair:null}))
 },[data])
 const patch=opts=>set(v=>({...v,...opts}))
 const close=()=>setDialog('')
 const choose=(id)=>{
  const r=assetBy[id]||roomBy[id]
  patch({floor:r?.floor||id,mode:'floor',stair:null,walk:false,target:r?id:null,reset:s.reset+1,top:false,
   layers:r?.color?{...s.layers,[r.color]:true}:s.layers});close()
 }
 const mode=m=>{patch({mode:m,target:null,walk:false,stair:null,top:false,reset:s.reset+1});close()}
 const walk=()=>{patch({mode:'floor',walk:!s.walk,top:false,stair:null});close()}
 const panel=d=>setDialog(v=>v===d?'':d)
 const detail=!!s.target&&!s.walk
 const normal=s.mode==='floor',l=levelBy[s.floor]
 const title=normal?l.name:s.mode==='stack'?'Exploded view':'Hotel exterior'
 useEffect(()=>{
  function key(e){
   if(e.key==='Escape'){
    if(dialog)close();else if(s.walk)walk();else if(s.target)mode('floor')
   }else if(e.target.tagName!=='INPUT'&&e.key==='/'){e.preventDefault();setDialog('search')}
  }
  window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)
 },[dialog,s])
 const pad=(k,Icon)=><button key={k} aria-label={'Move '+k} className={'pad-'+k} onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);api.current?.move(k,true)}} onLostPointerCapture={()=>api.current?.move(k,false)}><Icon size={18}/></button>
 return <div className="app">
  <header>
   <div className="brand"><Mark/><div>Three Seasons<small>HOTEL EXPLORER</small></div></div>
   <nav>{[['floor','Floor plan',Map],['building','Building',Box],['stack','Exploded',Layers]].map(([k,t,I])=>
   <button key={k} className={s.mode===k?'selected':''} onClick={()=>mode(k)}><I size={17}/>{t}</button>)}</nav>
   <div className="quick"><button className="search" title="Search rooms and devices" onClick={()=>panel('search')}><Search size={17}/><span>Search</span><kbd>/</kbd></button>
   <Guide/><Button label="Help" onClick={()=>panel('help')}><CircleHelp/></Button></div>
  </header>
  <div className={'workspace '+(detail?'details':'')+(s.walk?' walking':'')}>
   <main>
    <Viewport openStair={openStair} data={data} s={s} select={choose} api={api} compass={compass}/>
    <div className="title"><div className="eyebrow"><i/>{s.walk?'Walk  /  '+l.name:normal?'Level '+(s.floor==='G'?'00':short[s.floor]):'Three Seasons Hotel'}</div>
     {s.walk?<h1 key="current" ref={locationTitle}>{roomBy[s.target]?.name||roomBy[assetBy[s.target]?.roomId]?.name||title}</h1>:<h1 key="regular">{title}</h1>}
     <div className="summary">{s.walk?null:normal?<>{l.roomIds.length} rooms &amp; zones<span>·</span>{l.assetCount} assets</>:<>6 levels<span>·</span>Gatehouse<span>·</span>607 assets</>}</div>
    </div>
    {s.walk&&<canvas ref={locator} className="locator" width="338" height="164" aria-label="Current position on the floor"/>}
    <div className="rail">{['R','L3','L2','L1','G','B1','GT'].map(f=><button key={f} aria-label={levelBy[f].name} title={levelBy[f].name} className={normal&&s.floor===f?'sel':''} onClick={()=>choose(f)}>{short[f]}</button>)}</div>
    <div className="toptools">
     {normal&&s.floor!=='GT'&&<button className={'layers stairmenu '+(dialog==='stairs'?'active':'')} onClick={()=>panel('stairs')} title="Stairs"><StairIcon size={18}/>Stairs</button>}
     <button className={'layers '+(dialog==='layers'?'active':'')} onClick={()=>panel('layers')}><SlidersHorizontal size={17}/><span>Layers</span></button></div>
    {dialog==='stairs'&&<StairPanel floor={s.floor} nav={data.nav} preferred={preferred} start={start} close={close}/>}
    {(dialog==='layers'||dialog==='help')&&<Panel s={s} patch={patch} close={close} kind={dialog}/>}
    {!s.walk?<><div className="tools">
     <Button active={!s.top} label="Orbit view" onClick={()=>patch({top:false,reset:s.reset+1})}><Rotate3D/><span>Orbit</span></Button>
     <Button active={s.top} label="Top view" onClick={()=>{if(s.mode==='stack')mode('floor');patch({top:true,reset:s.reset+1})}}><LayoutGrid/><span>Top</span></Button>
     <Button label="Walk mode" onClick={walk}><Footprints/><span>Walk</span></Button>
     <i/>
     <Button label="Room labels" active={s.labels} onClick={()=>patch({labels:!s.labels})}><Tag/><span>Labels</span></Button>
     {normal&&<Button label="Equipment pins" active={s.pins} onClick={()=>patch({pins:!s.pins})}><Network/><span>Assets</span></Button>}
    </div>
    <div className="cam">
     <button className="north" aria-label="Face north" title="Face north" onClick={()=>api.current?.north()}><div ref={compass}><b>N</b><svg viewBox="0 0 16 24"><path d="M8 0L15 15L8 11L1 15Z" fill="#166b53"/><path d="M8 12L15 16L8 24L1 16Z" fill="#a1aaa8"/></svg></div></button>
     <div><Button label="Zoom in" onClick={()=>api.current?.zoom(.77)}><Plus/></Button><Button label="Zoom out" onClick={()=>api.current?.zoom(1.3)}><Minus/></Button><Button label="Fit view" onClick={()=>mode(s.mode)}><Scan/></Button></div>
    </div>
    <div className="hint"><Mouse size={14}/> Drag to rotate <span>·</span> Scroll to zoom <span>·</span> Right-drag to pan</div></>:
    <><div className="pad">{pad('w',ArrowUp)}{pad('a',ArrowLeft)}{pad('s',ArrowDown)}{pad('d',ChevronRight)}</div>
    <button className="exit" onClick={walk}><X size={17}/>Exit walk</button>{s.stair?.guided?<button className="walkhelp guiding" onClick={()=>api.current.pause()}><StairIcon/>Take over</button>:<div className="walkhelp">WASD to move · Drag to look</div>}</>}
   </main>
   {detail&&<Inspector s={s} select={choose} close={()=>mode('floor')} walk={walk}/>}
  </div>
  {dialog==='search'&&<SearchDialog data={data} close={close} s={s} select={choose}/>}
 </div>
}
class Boundary extends React.Component{
 state={error:false}
 static getDerivedStateFromError(){return {error:true}}
 render(){return this.state.error?<div className="loading"><Mark/><h2>3D view unavailable</h2><p>Enable WebGL 2 or open the illustrated guide.</p><Guide/></div>:this.props.children}
}
function App(){
 const [data,setData]=useState(),[error,setError]=useState(),[progress,setProgress]=useState(0)
 useEffect(()=>{readModel(setProgress).then(setData).catch(e=>{console.error(e);setError(e.message)})},[])
 if(!data)return <div className="loading"><Mark/><h2>Three Seasons</h2>{error?<><p>{error}</p><button className="primary" onClick={()=>location.reload()}>Try again</button><Guide/></>:<><p>{progress>=91?'Preparing the floor plans':'Loading hotel model'} · {progress}%</p><progress max="100" value={progress}/></>}</div>
 return <Explorer data={data}/>
}
createRoot(document.getElementById('root')).render(<Boundary><App/></Boundary>)
