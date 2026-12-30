import * as THREE from 'three'

// Finish indices are assigned once to the existing vertex colours. Pattern
// coordinates use architectural metres so the grain follows contiguous faces.
export function surfaceLookup(materials){
 const groups=[
  ['parquet'],['oak','walnut','wood','panel','veneer'],['tile','bath','tread'],
  ['rug','fabric','carpet','towel'],['wall','plaster'],['concrete','stone','paving'],
  ['lampwhite','lamp','led'],['pool'],['silver','steel','brass','bronze'],
  ['glass','glass2','sky','balcony']
 ]
 const map=new Map()
 groups.forEach((group,i)=>group.forEach(k=>{
  const [r,g,b]=materials[k];map.set((r<<16)|(g<<8)|b,i+1)
 }))
 return map
}
export function setFinishes(geometry,map,level){
 const colors=geometry.getAttribute('color'),a=colors.array
 const values=new Float32Array(colors.count)
 const localHeight=new Float32Array(colors.count)
 const position=geometry.getAttribute('position')
 for(let i=0;i<colors.count;i+=3){
  const p=i*colors.itemSize
  const type=map.get((a[p]<<16)|(a[p+1]<<8)|a[p+2])||0
  values.fill(type,i,i+3)
  for(let j=i;j<i+3;j++)localHeight[j]=position.getY(j)-level
 }
 geometry.setAttribute('finish',new THREE.BufferAttribute(values,1))
 geometry.setAttribute('alt',new THREE.BufferAttribute(localHeight,1))
}
function grainMap(){
 const s=256,data=new Uint8Array(s*s)
 let seed=4271
 for(let i=0;i<data.length;i++){
  seed=(seed*16807)%2147483647;data[i]=Math.floor(seed/2147483647*255)
 }
 const t=new THREE.DataTexture(data,s,s,THREE.RedFormat)
 t.minFilter=THREE.LinearMipMapLinearFilter;t.magFilter=THREE.LinearFilter
 t.wrapS=t.wrapT=THREE.RepeatWrapping;t.generateMipmaps=true;t.needsUpdate=true;return t
}
const vary=`
varying vec3 vCoord;
varying vec3 vFace;
varying float vFinish;
varying float vAlt;
`
const fragment=`
uniform sampler2D grain;
uniform sampler2D contacts;
uniform float inside;
float seam(vec2 p, float linewidth){
 vec2 edge=abs(fract(p+.5)-.5);
 vec2 w=max(fwidth(p),vec2(.0001));
 vec2 aa=1.-smoothstep(vec2(linewidth),w+vec2(linewidth),edge);
 aa *= (1.-smoothstep(vec2(.09),vec2(.44),w));
 return max(aa.x,aa.y);
}
`
const shade=`
vec3 aFace=abs(vFace);
vec2 uv=aFace.y>.55?vCoord.xz:vec2(aFace.x>.5?vCoord.z:vCoord.x,vCoord.y);
float noiseVal=texture2D(grain,uv*1.52).r-.5;
float tint=1.;
if(vFinish>.5 && vFinish<2.5){
 bool floorboard=vFinish<1.5;
 vec2 w=floorboard?uv.yx:uv;
 float width=floorboard?.19:.42;
 vec2 strips=w/vec2(width,1.42);
 strips.y+=floor(strips.x)*.377;
 float variation=texture2D(grain,floor(strips)/256.).r-.5;
 float wood=texture2D(grain,w*vec2(.38,.023)).r-.5;
 float fine=texture2D(grain,w*vec2(1.35,.068)+wood*.014).r-.5;
 tint+=wood*.21+fine*.29+variation*.21;
 if(floorboard)tint-=.31*seam(strips,.0035);
}else if(vFinish>2.5&&vFinish<3.5){
 vec2 tiles=uv/.68;
 tint+=noiseVal*.05-.21*seam(tiles,.0027)+.059*(texture2D(grain,floor(tiles)/256.).r-.5);
}else if(vFinish>3.5&&vFinish<4.5){
 tint+=.34*noiseVal+.07*(texture2D(grain,uv*vec2(.87,.24)).r-.5);
}else if(vFinish>4.5&&vFinish<5.5){
 tint+=noiseVal*.037;
 if(aFace.y<.4)tint*=.81+.18*smoothstep(.06,1.,vAlt)-.09*smoothstep(2.38,2.94,vAlt);
}else if(vFinish>5.5&&vFinish<6.5){
 tint+=noiseVal*.14+.155*(texture2D(grain,uv*.022).r-.5)-.11*seam(uv/3.,.001);
}else if(vFinish>7.5&&vFinish<8.5){
 vec2 flow=vec2(sin(uv.y*12.+sin(uv.x*5.)),cos(uv.x*14.+uv.y*7.));
 float wave=texture2D(grain,(uv+flow*.032)*.052).r;
 tint+=.83*(wave-.44)+.24*sin(uv.y*11.+uv.x+wave*4.);
}else if(vFinish>8.5&&vFinish<9.5){
 tint+=.095*noiseVal;
}else if(vFinish>9.5){
 tint+=.105*sin(uv.x*6.+uv.y*3.);
}
diffuseColor.rgb*=max(tint,.28);
`
function ambientContacts(nav,floors){
 // Blur the footprints of stationary objects at architectural scale. Using
 // floor-local heights keeps the same shading in plan, stack and walk.
 const width=864,height=384
 const el=document.createElement('canvas')
 el.width=width;el.height=height*floors.length
 const ctx=el.getContext('2d')
 ctx.fillStyle='white';ctx.fillRect(0,0,el.width,el.height)
 for(const [i,{id}] of floors.entries()){
  ctx.save();ctx.translate(0,height*i)
  ctx.beginPath();ctx.rect(0,0,width,height);ctx.clip()
  const top=id==='GT'?0:30
  ctx.shadowColor='rgba(0,0,0,.68)';ctx.shadowBlur=6
  ctx.fillStyle='#7f7f7f'
  for(const [x,n,X,N,type] of nav.levels[id].blocks){
   if(['void','vehicle ramp','pool'].includes(type))continue
   ctx.fillRect(x*12+16,(top-N)*12+8,(X-x)*12,(N-n)*12)
  }
  ctx.restore()
 }
 const map=new THREE.CanvasTexture(el)
 map.flipY=false
 return map
}
export function makeFinish(nav,floors){
 const plan=new THREE.MeshStandardMaterial({side:THREE.DoubleSide,vertexColors:true,roughness:.76})
 const indoor=new THREE.MeshBasicMaterial({side:THREE.DoubleSide,vertexColors:true,toneMapped:false})
 const noise=grainMap()
 const contacts=ambientContacts(nav,floors)
 const row=floors.map(({elevation,id},i)=>id==='GT'?'':('if(abs(base-('+elevation.toFixed(3)+'))<.03)row='+i+'.;')).join('\n')
 for(const m of [plan,indoor])m.onBeforeCompile=shader=>{
  shader.uniforms.grain={value:noise};shader.uniforms.inside={value:m===indoor?1:0}
  shader.uniforms.contacts={value:contacts}
  shader.vertexShader=vary+'attribute float finish; attribute float alt;\n'+shader.vertexShader.replace(
   '#include <begin_vertex>','#include <begin_vertex>\nvCoord = position; vFace=normal; vFinish=finish; vAlt=alt;')
  shader.fragmentShader=vary+fragment+shader.fragmentShader
    .replace('#include <color_fragment>','#include <color_fragment>\n'+shade)
    .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nif(vFinish>8.5)roughnessFactor=.27;')
    .replace('#include <opaque_fragment>',`
     if(inside>0.){
      // Use consistent, two-sided ambient fill and a directional key for
      // interiors independently of exterior shadow maps and plan lighting.
      vec3 face=normalize(vFace)*(gl_FrontFacing?1.:-1.);
      float sky=max(dot(face,vec3(-.34,.77,.54)),0.);
      float fill=max(dot(face,vec3(.67,.28,-.69)),0.);
      outgoingLight=diffuseColor.rgb*(vec3(.52,.50,.49)+vec3(.42,.39,.33)*sky+vec3(.19,.20,.23)*fill);
      float upward=smoothstep(.15,.8,vFace.y);
      float edge=smoothstep(0.,.65,vAlt);
      float downlight=.5+.5*cos(vCoord.x*1.676)*cos(vCoord.z*1.84);
      vec3 warm=vec3(1.,.904,.755);
      outgoingLight+=diffuseColor.rgb*warm*(.105+.16*downlight+.085*edge);
      outgoingLight*=.84+.14*edge+.06*upward;
      outgoingLight=outgoingLight/(1.+.245*outgoingLight);
     }else{
      float peak=max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b));
      if(peak>.78)outgoingLight*=(.78+.22*(1.-exp(-4.545*(peak-.78))))/peak;
     }
     if(vFinish>6.5&&vFinish<7.5)outgoingLight+=vec3(1.05,.76,.38);
     if(vFace.y>.8&&vAlt>-.01&&vAlt<.14){
      float base=vCoord.y-vAlt;
      float row=-1.;
      ${row}
      float north=30.;
      if(vCoord.z>6.&&abs(base)<.03){row=${floors.findIndex(f=>f.id==='GT')}.;north=0.;}
      if(row>=0.){
       vec2 cell=vec2((vCoord.x*12.+16.)/864.,(row+(8.+(north+vCoord.z)*12.)/384.)/${floors.length}.);
       outgoingLight*=mix(1.,texture2D(contacts,cell).r,.78);
      }
     }
     #include <opaque_fragment>`)
 }
 return {plan,indoor}
}

// Single texture atlas keeps all room-number and wayfinding signs in one draw.
export function wayfinding(nav,levels){
 const signs=Object.entries(nav.levels).flatMap(([f,l])=>l.signs.map(q=>[f,...q]))
 const canvas=document.createElement('canvas');canvas.width=2048;canvas.height=Math.ceil(signs.length/8)*80
 const ctx=canvas.getContext('2d'),vertices=[],uv=[]
 signs.forEach(([f,x,n,h,w,d,caption,r,theme],index)=>{
  const sx=(index%8)*256,sy=Math.floor(index/8)*80
  ctx.fillStyle=theme==='green'?'#0f4b43':theme==='hotel'?'#4a3024':'#242e2c'
  ctx.fillRect(sx,sy,256,80)
  ctx.fillStyle=theme==='hotel'?'#fee4a2':'#fff1cb'
  ctx.textAlign='center';ctx.textBaseline='middle'
  ctx.font=(theme==='hotel'?'bold 26px Georgia':'bold '+(caption.length<5?49:32)+'px Arial')
  ctx.fillText(caption,sx+128,sy+41,227)
  ctx.strokeStyle='#bf9b62';ctx.lineWidth=2;ctx.strokeRect(sx+6,sy+6,244,68)
  for(const [a,b] of [[0,0],[1,0],[1,1],[0,0],[1,1],[0,1]]){
   vertices.push(x+(a-.5)*w*Math.cos(r),h+(b-.5)*d+levels[f].elevation,-n-(a-.5)*w*Math.sin(r))
   uv.push((sx+2+a*252)/canvas.width,1-(sy+2+(1-b)*76)/canvas.height)
  }
 })
 const map=new THREE.CanvasTexture(canvas);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=4
 const geometry=new THREE.BufferGeometry()
 geometry.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3))
 geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2))
 const material=new THREE.MeshBasicMaterial({map,side:THREE.DoubleSide})
 return {geometry,material}
}
