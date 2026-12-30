"""Produce the P02 web model from the saved P01 export. Run with Python 3.10+."""
from pathlib import Path
import json,struct,math,random,itertools,os
from math import sin,cos,pi
from collections import defaultdict
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
src=Path(os.environ.get('HOTEL_BASE',root.parents[1]/'work/web-P01'))
public=root/'public'
def read(name):return json.loads((src/name).read_text(encoding='utf8'))
raw=(src/'hotel.glb').read_bytes()
length=struct.unpack_from('<I',raw,12)[0]
source=json.loads(raw[20:20+length]);base=28+length
doc={**source,'meshes':[],'accessors':[],'bufferViews':[],'scenes':[{'nodes':[],'name':'Three Seasons | walkable model'}],'nodes':[]}
doc['asset']={'version':'2.0','generator':'Hotel Explorer P02 | Blender coordination export and web details'}
blob=bytearray()
data=read('rooms.json');data['revision']='P02'
equip=read('equipment.json')
levels={a['id']:a['elevation'] for a in data['floors']}
order=list(levels)[:-1]
rise={k:round(levels[b]-levels[k],2) for k,b in zip(order,order[1:])}|{'R':3.06,'GT':3.2}
palette=dict(ink='233138',carbon='302e2b',dark='494944',silver='9aabb6',steel='49595c',cream='fbe7ce',plaster='eaddcd',clay='ba5937',sand='cc8454',almond='f1cfa0',ash='dfd6c6',linen='faf6ee',porcelain='fffefe',glass='517682',glass2='7395a9',sky='adc8cc',copper='b47546',brass='c4985c',oak='ad7851',wood='70452f',floor='d5b48e',stone='bcbcb8',slate='656c7b',paving='9c9793',balcony='648e97',road='50545c',paint='f8edd9',carpet='345c59',azure='2c7eb5',teal='196860',honey='cc8946',lamp='ffe4a8',sunset='efa052',ever='184936',grass='6e8b46',hedge='447343',leaf='89ab47',pool='2eb4c5',blue='0767ec',green='00c55d',red='f32640',orange='ff8210',purple='963bf1',cyan='00dcef',txt='102d45',wash='e3eff1',led='8bfac8',map='efece4',walnut='80533a',bronze='96653e',terracotta='af5742',tile='d4c8b6',parquet='bf9269',rug='c5a07e',bath='adbbba',wall='f1e9dc',concrete='acaeac',tread='d4cec0',crease='293f3b',panel='69432f',fabric='dfd2bb',lampwhite='ffedbe',towel='fffaf2',trim='a18362',water='3399ab',drum='236a64',veneer='94603c')
@lru_cache(None)
def rgba(c):
 s=palette.get(c,c)
 return bytes([round((int(s[j:j+2],16)/255)**2.2*255) for j in [0,2,4]]+[255])
def attr(raw,limits=None):
 idx=len(doc['bufferViews'])
 doc['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(raw),target=34962))
 blob.extend(raw);c=len(doc['accessors'])
 a=dict(bufferView=idx,count=len(raw)//12,type='VEC3',componentType=5126)
 if limits=='color':a.update(normalized=True,count=len(raw)//4,type='VEC4',componentType=5121)
 elif limits:a.update(min=limits[0],max=limits[1])
 doc['accessors'].append(a);return c
def getraw(m,k):
 ac=source['accessors'][source['meshes'][m]['primitives'][0]['attributes'][k]]
 bv=source['bufferViews'][ac['bufferView']]
 i=base+bv['byteOffset']
 return raw[i:i+bv['byteLength']]
def emit(title,arrays):
 p,n,c=arrays
 assert len(p)>0 and len(p)==len(n)==3*len(c),title
 coords=list(zip(*struct.iter_unpack('<fff',p)))
 lo,hi=([fn(d) for d in coords] for fn in [min,max])
 a={'POSITION':attr(p,(lo,hi)),'NORMAL':attr(n),'COLOR_0':attr(c,'color')}
 mid=len(doc['meshes'])
 doc['meshes'].append({'name':title,'primitives':[{'material':0,'attributes':a}]})
 return mid
def addnode(node):
 doc['scenes'][0]['nodes'].append(len(doc['nodes']));doc['nodes'].append(node)
def pack(f,kind,b):
 if not b[0]:return
 name=f+' | '+kind
 addnode(dict(name=name,extras={'level':f,'layer':kind},mesh=emit(name,b),translation=[0,levels[f],0]))
def arrays():return [bytearray(),bytearray(),bytearray()]
def batch(kind):
 global buf
 buf=layers[kind]
def tri(a,b,c,color):
 x,y,z=a;vx,vy,vz=b[0]-x,b[1]-y,b[2]-z;wx,wy,wz=c[0]-x,c[1]-y,c[2]-z
 nx,ny,nz=vy*wz-vz*wy,vz*wx-vx*wz,vx*wy-vy*wx
 norm=math.hypot(nx,ny,nz)
 if norm<1e-10:return
 buf[0].extend(struct.pack('<9f',x,z,-y,b[0],b[2],-b[1],c[0],c[2],-c[1]))
 buf[1].extend(struct.pack('<fff',nx/norm,nz/norm,-ny/norm)*3)
 buf[2].extend(rgba(color)*3)
def quad(a,b,c,d,col):
 tri(a,b,c,col);tri(c,d,a,col)
def box(x,y,z,w,d,h,c,r=0):
 if min(w,d,h)<.0001:return
 co,si=cos(r),sin(r);pts=[(x+co*i-si*j,y+si*i+co*j,z+k) for k in (-h/2,h/2) for i,j in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
 for a,b,i,j in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:quad(pts[a],pts[b],pts[i],pts[j],c)
def span(x,y,X,Y,z,h,c):box((x+X)/2,(y+Y)/2,z+h/2,abs(x-X),abs(y-Y),h,c)
def tube(a,b,r,c,n=8,rt=None):
 dx,dy,dz=[v-u for u,v in zip(a,b)];ln=math.hypot(dx,dy,dz)
 if ln<.000001:return
 dx,dy,dz=dx/ln,dy/ln,dz/ln
 m=math.hypot(dx,dy);i=(-dy/m,dx/m,0) if m>1e-6 else (1,0,0)
 j=(-dz*i[1],dz*i[0],dx*i[1]-dy*i[0])
 def ring(centre,radius):return [tuple(x+radius*(v*cos(k*2*pi/n)+u*sin(k*2*pi/n)) for x,v,u in zip(centre,i,j)) for k in range(n)]
 A=ring(a,r);B=ring(b,rt if rt!=None else r)
 for k in range(n):
  quad(A[k-1],A[k],B[k],B[k-1],c);tri(A[k],A[k-1],a,c);tri(B[k-1],B[k],b,c)
def cyl(x,y,z,r,h,c,n=12,rt=None):tube((x,y,z-h/2),(x,y,z+h/2),r,c,n,rt)
def strip(x,y,X,Y,z,h,t,c):box((x+X)/2,(y+Y)/2,z,math.hypot(x-X,y-Y),t,h,c,math.atan2(Y-y,X-x))
def block(x,y,w,d,kind='wall'):
 blocks.append([round(q,4) for q in (x-w/2,y-d/2,x+w/2,y+d/2)]+[kind])
def plaque(x,y,z,width,height,text,rot=0,theme='dark'):
 signs.append([x,y,z,width,height,text,rot,theme])
# Plan origins are measured east and north. Local t runs across both flights.
cores=[dict(key='east',x=50.18,n=14.78,length=4.92,width=2.88,levels=order),dict(key='west',x=3.04,n=14.10,length=4.92,width=2.84,levels=order[:-1])]
for core in cores:
 core['flights']=[]
 for fl,upper in zip(core['levels'],core['levels'][1:]):
  steps=round(rise[fl]/.17)
  a=steps//2;b=steps-a
  core['flights'].append(dict(low=fl,high=upper,up=a,back=b,going=.3,riser=.17,turn=round((max(a,b)-1)*.3,3)))
def local(core,d,t):
 return (core['x']-d,core['n']+t) if core['key']=='east' else (core['x']-t,core['n']+d)
def rect(core):
 a,b=local(core,0,0);c,d=local(core,core['length'],core['width'])
 return (min(a,c),min(b,d),max(a,c),max(b,d))
def subtract(rects,cut):
 X,Y,U,V=cut
 for x,y,u,v in rects:
  if U<=x or X>=u or V<=y or Y>=v:yield x,y,u,v;continue
  for a,b,c,d in [(x,y,X,v),(U,y,u,v),(max(X,x),y,min(u,U),Y),(max(X,x),V,min(u,U),v)]:
   if a<c and b<d:yield a,b,c,d
def patch(area,holes,z,h,color):
 shapes=[area]
 for hole in holes:shapes=list(subtract(shapes,hole))
 for r in shapes:span(*r,z,h,color)
def slabs():
 batch('Deck')
 holes=[rect(c) for c in cores if f in c['levels'] and f!='B1']
 if f in ['L1','L2','L3']:holes.append((60,13.1,67.32,17.91))
 if f=='G':holes.append((22.5,.1,37.5,4.91))
 plates=[(0,0,67.5,18),(45,18,67.5,28),(0,18,3.18,19.18)]
 if f=='R':plates=[(45,0,67.5,28)]
 if f=='GT':plates=[(46,-14,48.7,-8)]
 for area in plates:patch(area,holes,-.20,.2,'concrete' if f in ('G','B1','R') else 'parquet' if f in ('L1','L2') else 'tile')
 patch(rect(cores[0]),[],-.02,.02,'concrete') if f=='B1' else None
 if f in ('L1','L2'):
  patch((.1,8.15,54,9.85),holes,0,.021,'carpet')
  patch((52.5,8.15,67.45,20),holes,0,.023,'tile')
  for n in [8.31,9.69]:
   for j in [0,.04]:box(26.36,n+j,.024,52.3,.018,.004,'brass')
 if f=='G':
  patch((45,7.5,67.5,28),holes,0,.019,'tile')
  span(21.94,18,45,28,-.2,.2,'paving')
  span(37,18,45,28,0,.021,'parquet')
  span(45,5.9,67.5,7.48,.001,.023,'stone')
 if f=='L3':patch((5.25,.1,37.5,17.9),holes,0,.019,'carpet')
 if f in ('L1','L2','L3'):
  block(63.7,15.5,7.55,5,'void')
  if f=='L3':
   for yy in (13.06,17.9):box(63.75,yy,.54,7.5,.08,1.06,'balcony')
   box(60,15.5,.54,.08,4.87,1.06,'balcony')
  for a,b,x,y in [(60,13.06,67.5,13.06),(60,17.9,67.5,17.9),(60,13.06,60,17.9)]:
   strip(a,b,x,y,1.09,.072,.081,'wood')
   for i in range(7):box(a+(x-a)*i/6,b+(y-b)*i/6,.57,.046,.046,1.11,'ink')
 batch('Ceiling')
 above=[rect(c) for c in cores if f in c['levels'][:-1]]
 if f in ('G','L1','L2'):above.append((60,13.1,67.32,17.91))
 if f=='B1':above.append((22.5,.1,37.5,4.91))
 for area in ([(45,11.9,52.5,18)] if f=='R' else plates):
  patch(area,above,rise[f]-.213,.011,'wall')
 if f=='G':
  span(37,18,45,28,3.57,.12,'walnut')
  for x in (37.23,44.76):
   for y in (18.21,27.78):box(x,y,1.8,.18,.18,3.6,'panel')
 batch('Interiors')


def staircase(c):
 east=c['key']=='east';width=c['width'];half=width/2
 def P(d,t,z):return (*local(c,d,t),z)
 def B(d,t,z,l,w,h,col):
  box(*P(d,t,z),l if east else w,w if east else l,h,col)
 def rail(d0,d1,t,z0,z1):
  for k,offset in enumerate((.31,.62,.94)):
   tube(P(d0,t,z0+offset),P(d1,t,z1+offset),.031 if k==2 else .014,'walnut' if k==2 else 'steel')
  for j in range(5):
   a=j/4;z=z0+(z1-z0)*a
   B(d0+(d1-d0)*a,t,z+.44,.043,.044,.99,'ink')
 if f not in c['levels']:return
 batch('Stairs')
 if f==c['levels'][-1]:
  # Finish the upper floor beside the descending flight.
  for t in (.06,half-.06):B(.015,t,.526,.055,.052,1.05,'steel')
  for k in (.3,.64,1.04):B(.015,half/2,k,.065,half,.053,'walnut')
  batch('Interiors');return
 flight=next(r for r in c['flights'] if r['low']==f)
 turn=flight['turn'];zmid=.17*flight['up'];run=.30
 # The last rise is onto the landing itself. Every tread has a closed riser.
 for j,count in enumerate([flight['up'],flight['back']]):
  t=half*(.5+j);runEnd=(count-1)*run;z0=rise[f] if j else 0;sn=-1 if j else 1
  for i in range(count-1):
   z=z0+(.17*(i+1) if not j else -.17*(i+1))
   d=run*(i+.5)
   B(d,t,z-.123,run+.002,half-.022,.248,'tread')
   B(d,t,z-.016,.308,half-.018,.034,'ash')
   B(d+(-.103 if not j else .102),t,z+.001,.032,half-.085,.005,'brass')
  if runEnd<turn:B((runEnd+turn)/2,t,zmid-.11,turn-runEnd,half-.018,.22,'ash')
  for tv in [j*half+.046,(j+1)*half-.046]:
   rail(0,runEnd,tv,z0,zmid)
   # Solid diagonal stringer with a dark reveal.
   for dz,r,col in [(-.17,.083,'stone'),(-.06,.034,'steel')]:
    tube(P(0,tv,z0+dz),P(runEnd,tv,zmid+dz),r,col,6)
  if f=='B1' and j:
   for t1 in [half,width-.1]:B(0,t1,.53,.058,.054,1.06,'ink')
   for off in (.28,.68,1.05):B(0,t,off,.066,half,.047,'walnut')
 B((turn+c['length'])/2,half,zmid-.104,c['length']-turn,width,.208,'tile')
 for i in range(2):B(turn+.085+i*.08,half,zmid+.003,.021,width-.12,.006,'brass')
 end=c['length']-.045
 tube(P(end,.13,zmid+.96),P(end,width-.13,zmid+.96),.035,'walnut')
 for t in [.16,width-.16]:B(end,t,zmid+.46,.042,.04,.95,'ink')
 # Location boards face the arriving visitor.
 tx,ty=local(c,c['length']+.012,half)
 if east:plaque(tx,ty,zmid+1.45,1.36,.49,f+'   /   '+flight['high'],pi/2)
 else:plaque(tx,ty,zmid+1.45,1.34,.49,f+'   /   '+flight['high'])
 batch('Interiors')
def wall(x,y,X,Y,door=None,w=.98,c='wall',d=.145):
 along=abs(X-x)>abs(Y-y);a,b=sorted((x,X) if along else (y,Y))
 def panel(l,r):
  if r-l<.001:return
  m=(l+r)/2;cx,cy=(m,y) if along else (x,m);width,depth=(r-l,d) if along else (d,r-l)
  block(cx,cy,width,depth)
  batch('Partitions')
  box(cx,cy,.57,width,depth,1.14,c)
  box(cx,cy,.065,width+.023,depth+.023,.13,'walnut' if f not in ['B1','R'] else 'steel')
  box(cx,cy,1.14,width+.002,depth+.002,.015,'trim')
  batch('FullHeight')
  box(cx,cy,(1.14+rise[f]-.2)/2,width,depth,rise[f]-1.34,c)
  box(cx,cy,rise[f]-.295,width+.025,depth+.025,.16,'ash')
 if door==None:panel(a,b)
 else:
  panel(a,door-w/2);panel(door+w/2,b)
  u,v=(door,y) if along else (x,door)
  doors.append([round(u,4),round(v,4),along,w])
  batch('FullHeight')
  span(u-(w if along else d)/2,v-(d if along else w)/2,u+(w if along else d)/2,v+(d if along else w)/2,2.23,rise[f]-2.425,c)
  box(u,v,2.217,w+.12 if along else .2,.2 if along else w+.12,.09,'walnut')
  for j in [-1,1]:
   for z,h,group in [(.57,1.14,'Partitions'),(1.68,1.1,'FullHeight')]:
    batch(group)
    box(u+j*w/2*along,v+j*w/2*(not along),z,.072 if along else .195,.195 if along else .072,h,'walnut')
  batch('Partitions')
  box(u,v,.026,w if along else .17,.17 if along else w,.015,'brass')
 batch('Interiors')
def outline(x,y,X,Y,door=None):
 wall(x,y,X,y,door);wall(x,Y,X,Y);wall(x,y,x,Y);wall(X,y,X,Y)
def core(east):
 if east:
  lx,ly=46.26,13.16
  wall(45,11.9,52.5,11.9,50,1.36)
  wall(52.5,11.9,52.5,18,13.6,1.55)
  wall(45,18,52.5,18,51.25 if f in ('B1','G','L1','L2','L3') else None)
  wall(45,11.9,45,18);wall(45.14,14.62,49.64,14.62)
  wall(45.14,14.62,45.14,17.91)
 else:
  lx,ly=6.28,16.72
  wall(0,13,7.5,13,4.1 if f=='L3' else 3.97)
  wall(0,13,0,19.16);wall(0,19.16,3.18,19.16);wall(3.18,14.1,3.18,19.16)
  wall(3.18,18,7.5,18);wall(7.5,13,7.5,18);wall(5.1,13,5.1,15.5,14.06)
 # Both lift doors face the clear lobby rather than opening into the stair.
 for dx in [-1,1]:wall(lx+dx*1.15,ly-1.12,lx+dx*1.15,ly+1.12)
 wall(lx-1.15,ly+1.12,lx+1.15,ly+1.12)
 block(lx,ly,2.27,2.25,'lift')
 if east:
  # East car opens on the right, towards the lobby.
  xx=lx+1.24
  for j in [-.455,.455]:box(xx,ly+j,1.119,.086,.895,2.238,'silver')
  box(xx+.014,ly,2.26,.142,2.14,.133,'ink')
  box(xx+.08,ly-.973,1.13,.06,.123,.23,'brass')
  plaque(xx+.105,ly,2.462,1.13,.254,'LIFT   /   '+f,pi/2)
 else:
  for j in [-.51,.51]:box(lx+j,ly-1.08,1.118,.995,.108,2.24,'silver')
  box(lx,ly-1.09,2.29,2.24,.14,.16,'ink')
  box(lx+.91,ly-1.17,1.04,.12,.05,.24,'brass')
  plaque(lx,ly-1.17,2.49,1.14,.24,'LIFT   /   '+f)
 box(lx,ly,.07,2.17,2.1,.12,'slate')
 staircase(cores[0 if east else 1])
def seat(x,y,c='carpet',r=0):
 for a in [-.183,.183]:
  for b in [-.17,.17]:box(x+a*cos(r)-b*sin(r),y+a*sin(r)+b*cos(r),.22,.042,.042,.43,'walnut')
 box(x,y,.428,.46,.44,.102,'teal',r);box(x+sin(r)*.2,y-cos(r)*.2,.674,.48,.085,.48,c,r)
def desk(x,y,w=1.5,d=.65):
 box(x,y,.754,w,d,.083,'oak')
 for i in [-1,1]:box(x+i*(w/2-.07),y,.377,.07,d,.748,'panel')
 box(x,y+d*.31,.55,w-.065,.043,.31,'walnut')
 block(x,y,w-.1,d-.07,'fixture')
def sofa(x,y):
 box(x,y,.27,2.58,.93,.38,'walnut')
 for i in [-1,1]:box(x+i*1.27,y,.392,.172,1.03,.684,'carpet')
 for i in [-1,0,1]:box(x+i*.794,y,.464,.781,.91,.225,'teal')
 block(x,y,2.61,.94,'fixture')
def table(x,y):
 cyl(x,y,.408,.086,.747,'panel');cyl(x,y,.057,.37,.101,'brass');cyl(x,y,.8,.82,.09,'linen',20)
 block(x,y,1.53,1.53,'fixture')
 cyl(x,y,.99,.095,.29,'teal',8,.06)
 for j in range(4):
  a=j*pi/2;seat(x+1.12*sin(a),y-1.12*cos(a),'oak',a)
  cyl(x+.56*sin(a),y-.56*cos(a),.854,.152,.016,'ash')
  cyl(x+.56*sin(a),y-.56*cos(a),.868,.122,.017,'porcelain')
def reception():
 x,y=55.42,9.37
 desk(x,y,5.73,.9)
 box(x,y+.412,.577,5.69,.09,1.11,'walnut')
 for i in range(50):box(x-2.75+i*.112,y+.47,.575,.055,.045,.97,'veneer')
 box(x,y+.47,1.142,5.8,.32,.063,'ash')
 box(x,y+.51,.093,5.69,.036,.03,'lampwhite')
 box(x,7.75,1.505,5.97,.095,2.95,'panel')
 for dx in [-2.57,-2.38,-2.19,2.19,2.38,2.57]:box(x+dx,7.84,1.506,.089,.11,2.91,'brass')
 plaque(x,7.86,2.13,3.93,.77,'THREE SEASONS',pi,'hotel')
 for dx in [-1.86,.12,1.93]:
  box(x+dx,y,.923,.054,.059,.272,'ink');box(x+dx,y,1.119,.483,.043,.305,'ink')
  box(x+dx,y-.023,1.119,.443,.01,.266,'glass')
def auditorium(x,y):
 box(x,y,.265,.52,.55,.484,'panel');box(x,y,.533,.54,.57,.154,'teal')
 box(x+.244,y,.822,.126,.562,.592,'carpet')
def planter(x,y,sz=1):
 cyl(x,y,.298*sz,.234*sz,.58*sz,'clay',10,.315*sz)
 cyl(x,y,.56*sz,.31*sz,.1*sz,'wood')
 for j in range(9):
  a=2*pi*j/9;ax=cos(a)*.355*sz;ay=sin(a)*.355*sz
  z=(.98+.105*(j%4))*sz
  pa=(x,y,.53*sz);pb=(x+ax,y+ay,z);pc=(x+1.43*ax,y+1.43*ay,z+.117*sz)
  quad(pa,(pb[0]-.24*ay,pb[1]+.24*ax,z-.079),pc,(pb[0]+.24*ay,pb[1]-.24*ax,z-.079),'hedge' if j%2 else 'ever')
def cushion(x,y,z,w,d,h,cloth,lean=0):
 def edge(t,scale):
  pts=[]
  for k in range(16):
   a=k*pi/8
   def roundcorner(u):return math.copysign(abs(u)**.48,u)
   pts.append((x+roundcorner(cos(a))*w*scale/2, y+roundcorner(sin(a))*d*scale/2+lean*t,z+h*t/2))
  return pts
 base=edge(-1,.54)
 for t,r in ((-.84,.82),(-.54,.95),(0,1),(.54,.95),(.84,.82),(1,.54)):
  nxt=edge(t,r)
  for k in range(16):quad(base[k-1],base[k],nxt[k],nxt[k-1],cloth)
  base=nxt
 for k in range(16):
  tri(base[k-1],base[k],(x,y+lean,z+h*.52),cloth)
  bot=edge(-1,.54)
  tri(bot[k],bot[k-1],(x,y-lean,z-h*.52),cloth)
def bed(x,y,sign=1):
 box(x,y,.043,1.64,2.051,.086,'ink')
 box(x,y,.211,1.69,2.13,.393,'panel');box(x,y,.474,1.73,2.097,.225,'linen')
 box(x,y-.156*sign,.588,1.754,1.79,.158,'towel')
 box(x,y-.635*sign,.69,1.76,.524,.056,'carpet')
 for j in [-1,1]:
  box(x,y-(.64+.192*j)*sign,.72,1.765,.024,.007,'brass')
  cushion(x+j*.398,y+.71*sign,.764,.76,.49,.217,'porcelain')
  cushion(x+j*.329,y+.39*sign,.839,.48,.237,.37,'terracotta' if j==1 else 'teal',.053*sign)
 box(x,y+1.086*sign,.79,2,.124,1.56,'walnut')
 for i in range(5):box(x+(i-2)*.386,y+1.014*sign,1.043,.367,.066,.949,'rug')
 block(x,y,1.76,2.19,'fixture')
 # Reading lamp and nightstand
 qx=x-1.168;qy=y+.71*sign
 box(qx,qy,.289,.5,.489,.545,'walnut');box(qx,qy,.574,.551,.539,.048,'oak')
 cyl(qx,qy,.612,.119,.036,'brass');cyl(qx,qy,.808,.021,.392,'brass')
 cyl(qx,qy,1.02,.175,.256,'lampwhite',12,.12)
def suite(num,x,y,sg,w):
 # Bathroom, wardrobe and bedroom details from the repeated room layout.
 l=x-w/2;r=x+w/2
 box(x-.796,y+sg*.98,.017,.788,1.015,.028,'rug')
 box(x-.505,y+sg*4.959,.019,2.33,1.604,.036,'rug')
 for dx in [-1.1,1.1]:box(x-.505+dx,y+sg*4.959,.039,.028,1.572,.006,'towel')
 box(l+.39,y+sg*1.287,1.106,.565,1.848,2.19,'veneer')
 for off in [-.464,.464]:
  box(l+.681,y+sg*1.287+off,1.144,.047,.889,2.041,'panel')
  box(l+.71,y+sg*1.287+off*.26,1.08,.047,.032,.341,'brass')
 block(l+.392,y+sg*1.287,.58,1.84,'fixture')
 # Wall return for GRMS controller, timber TV panel and grounded data outlet.
 box(x-.098,y+sg*.237,.862,.207,.114,1.69,'wall')
 box(x-1.655,y+sg*3.86,.375,.128,.117,.73,'walnut')
 box(l+.115,y+sg*5.91,1.41,.065,1.64,1.151,'veneer')
 # Curtain folds are on the inside of the exterior window.
 batch('FullHeight')
 for sn in (-1,1):
  for i in range(4):
   box(x+sn*(.79+.087*i),y+sg*(7.927+.036*(i%2)),1.402,.083,.11,2.61,'fabric' if i%2 else 'ash')
 box(x,y+sg*7.953,2.758,2.62,.148,.126,'walnut')
 # Framed mirror and tap above the vanity.
 box(r-.131,y+sg*.547,1.525,.061,.783,1.112,'bronze')
 box(r-.162,y+sg*.547,1.525,.033,.699,1.021,'sky')
 plaque(x-.036,y-sg*.109,1.51,.429,.207,f[1]+str(num).zfill(2),pi if sg==-1 else 0)
 batch('Interiors')
 box(r-.352,y+sg*.51,.857,.407,.393,.076,'stone');box(r-.33,y+sg*.51,.903,.302,.301,.023,'porcelain')
 box(r-.232,y+sg*.767,1.023,.059,.081,.258,'silver')
 box(x+.548,y+sg*2.191,.49,.42,.21,.789,'linen')
 box(r-.472,y+sg*1.971,.075,.784,.789,.056,'bath')
 box(r-.472,y+sg*1.55,1.06,.78,.041,1.98,'balcony')
 block(r-.45,y+sg*1.952,.755,.762,'fixture')
def ceiling(x,y,z=None,r=.156):
 batch('Ceiling');h=rise[f]-.216 if z is None else z
 cyl(x,y,h-.027,r+.028,.057,'brass',10);cyl(x,y,h-.062,r,.019,'lampwhite',12)
 batch('Interiors')
units={}


def unitside(n):
 if n<19:return 67.5-3.75*(n-.5),8.15,-1,3.75
 if n<28:return 7.5+37.5/9*(n-18.5),9.85,1,37.5/9
 return 45+(n-27.5)*5.625,20,1,5.625
def unit(n):
 x,y,sg,w=unitside(n);l=x-w/2;r=x+w/2
 units['U%02d'%n]=(x,y,sg,w)
 wall(l,y,r,y,x-.79);wall(l,y,l,y+sg*8.08)
 if n in [1,27,31]:wall(r,y,r,y+sg*8.08)
 wall(x+.08,y,x+.08,y+sg*2.45,y+sg*1.18,.76)
 wall(x+.08,y+sg*2.45,r,y+sg*2.45)
 span(x+.14,y+sg*.1,r-.06,y+sg*2.39,.02,.035,'sky')
 cyl(x+.57,y+sg*1.89,.26,.25,.45,'linen')
 box(r-.43,y+sg*.53,.44,.65,.66,.79,'porcelain')
 bed(x+.44,y+sg*6.36,sg);desk(x-1.32,y+sg*3.32,.77,1.39);suite(n,x,y,sg,w)
 if n>=28:
  wall(x-.45,y+sg*4,x-.45,y+sg*8,y+sg*4.67,.98)
  box(x-1.98,y+sg*6.3,.39,.76,2,.68,'carpet')
  cyl(x-1,y+sg*6.39,.28,.4,.5,'oak')
def outside():
 if f in ['L1','L2','L3','B1']:
  for a,b,c,d in [(0,0,67.5,0),(0,0,0,18),(3.18,18,45,18),(45,18,45,28),(45,28,67.5,28),(67.5,0,67.5,28)]:
   box((a+c)/2,(b+d)/2,.39,max(.2,c-a),max(.2,d-b),.78,'plaster')
 if f=='G':
  for a,b,c,d in [(45,7.5,47.11,7.5),(49.26,7.5,67.5,7.5),(67.5,7.5,67.5,28),(45,28,67.5,28),(45,18,45,28),(45,7.5,45,12)]:
   box((a+c)/2,(b+d)/2,.25,max(.18,c-a),max(.18,d-b),.5,'plaster')
  for xx in range(10):
   for yy in [.23,17.8]:box(xx*7.5,yy,.64,.55,.55,1.28,'plaster')
def park():
 for s,x1,x2,yy in [(1,12.5 if f=='G' else 7.5,45,15.47),(0,0,22.5,2.54)]:
  for j in range(int((x2-x1)/2.5)+1):
   xx=x1+2.5*j;box(xx,yy,.03,.068,4.9,.02,'linen');box(xx+1.22,yy+(1.87 if s else -1.87),.086,1.43,.18,.16,'slate')
 for i in range(14):box(1.5+i*3,8.83,.035,1.5,.11,.021,'paint')
 if f=='B1':
  for a,b,c,d in [(45,18,47.5,28),(45,0,47.5,5),(65,12.5,67.5,28),(65,0,67.5,7.5)]:
   wall(a,b,c,b,a+1.24 if b!=18 else None);wall(a,d,c,d);wall(a,b,a,d);wall(c,b,c,d,20.6 if b==18 else None)
  wall(22.5,5,37.5,5);wall(37.5,0,37.5,5);wall(32,0,32,5,2.7)
  for i in range(12):
   box(62.5,i*2.5,.033,5,.07,.02,'paint')
   if i<3 or i>7:box(50,i*2.5,.033,5,.07,.02,'paint')
  for i in range(8):box(7.5+i*7.5,12.92,1.43,.45,.45,2.86,'ash')
 else:
  for i in range(30):box(22.75+i*.5,2.54,.02-(i+.5)*3.06/30,.39,4.72,.029,'slate')
  for i in [-1,1]:box(30,2.54+i*2.4,.34,15,.12,.63,'ash')
def interiors():
 outside()
 if f!='GT':
  if f!='R':core(False)
  core(True)
 if f in ('B1','G'):park()
 if f=='G':
  outline(7.5,13,12.5,18,9.6)
  for i in range(4):
   box(8.25+i*1.11,17.3,.55,.94,.97,1.1,'linen');tube((8.25+i*1.11,16.78,.57),(8.25+i*1.11,16.71,.57),.32,'glass',12)
  desk(10.6,15.6,2.6)
  wall(63.5,18,63.5,28,22.8,1.5);wall(63.5,18,67.5,18,65.6,1.2)
  desk(65.44,23.87,2.74,1.34);desk(65.5,27.1,3.4)
  for a,b in [(47.4,20.5),(47.4,25.3),(52,20.5),(52,25.3),(56.4,20.5),(56.4,25.3),(61,25.3),(61,20.5),(39,20.5),(42.8,25.3),(39,25.3),(42.8,20.5)]:table(a,b)
  span(21.92,18.64,33.21,25.03,-.19,.22,'ash');span(22.5,19.15,32.55,24.5,0,.07,'pool')
  for i in range(11):box(22.7+i*.96,21.8,.074,.024,5.31,.003,'sky')
  for i in range(4):
   box(35,19.5+i*1.93,.26,2.23,.81,.31,'oak')
   box(35,19.5+i*1.93,.47,2.16,.76,.15,'cream')
  for a,b in [(58.7,60.89),(60.89,64.9),(64.9,67.45)]:
   wall(a,7.5,a,12.3);wall(a,12.3,b,12.3,61.9 if a==60.89 else a+.7,.94)
  wall(67.45,7.5,67.45,12.3)
  desk(59.88,9.4,1.876);reception()
  for x in [53.7,55.5,57.3]:seat(x,10.24,'dark',pi)
  for i in range(2):
   sofa(54.8+i*3.85,15.15)
   box(54.8+i*3.85,15.61,.78,2.73,.18,.52,'carpet')
   box(54.8+i*3.85,13.74,.29,1.53,.81,.55,'oak')
 if f in ('L1','L2'):
  for i in range(1,32):unit(i)
  outline(0,9.85,3,13,2.34);outline(5.31,9.85,7.5,13,6.13)
  outline(45,9.85,47.68,11.9,47.01)
  for x in [54,58,62,66]:
   box(x,10.88,.45,2,.89,.78,'carpet');cyl(x,12.21,.35,.47,.61,'oak')
  for yy in (13.06,17.9):box(63.75,yy,.54,7.5,.08,1.06,'balcony')
  box(60,15.5,.54,.08,4.87,1.06,'balcony')
 if f=='L3':
  wall(5.26,0,5.26,13,9.2,1.52);pass
  wall(37.5,0,37.5,18,10,1.86);wall(37.5,8,45,8,42.83);wall(45,0,45,8)
  wall(45,8,52.5,8,51.4);wall(52.5,0,52.5,8);wall(52.5,8,60,8,58.8)
  wall(37.5,13,44,13,39.2);wall(44,13,44,18,14.4);wall(40.7,13,40.7,18)
  for i in range(7):box(37.59+i*.97,16.99,.88,.09,1.9,1.7,'linen')
  outline(47.55,10.84,50.22,8.21,49.41)
  box(8,9,.27,4.4,13,.5,'oak');box(6.38,9,1.93,.2,9,2.77,'ink');box(6.51,9,1.96,.08,8.6,2.41,'sky')
  for j in range(17):
   for i in range(18):auditorium(12.35+j*1.19+(j//9)*1.55,1.41+i*.793+1.41*(i//9))
  for i in range(6):
   box(56.5+1.83*i,3.11,.26,1.1,3,.31,'slate');box(56.5+1.83*i,3.11,.42,.89,2.78,.05,'ink')
   box(56.5+1.83*i,4.24,.97,.77,.2,1.22,'steel')
  for i in range(3):box(46.7+i*2,2,.53,1.22,2.6,1,'linen')
  desk(35.57,14.72,2.74);desk(41.4,3.5,3.8);desk(48.25,5.4,3.8)
  wall(45,19.85,67.5,19.85,56.44);wall(51.4,22.9,51.4,28,23.9);wall(61.24,22.9,61.24,28,23.9)
  for i in (45,61.26):
   wall(i,22.9,i+6.16,22.9,i+3);wall(i+4,19.85,i+4,22.9,20.83)
   bed(i+3.2,26,1)
  table(54.44,25.36);desk(57.7,22.65,2.36);box(59.75,25.55,.49,1.2,3.5,.93,'teal')
 if f=='GT':
  outline(46,-14,48.7,-8,47.34);desk(47.36,-10.94,2.23)
  pass
 if f=='R':
  for j in range(3):
   for i in range(3):
    box(55.2+i*4.44,22+j*2,.32,3.95,1.67,.55,'steel')
    box(55.2+i*4.44,22+j*2,.61,3.75,1.5,.06,'glass')
    for dx in range(7):box(53.48+i*4.44+dx*.57,22+j*2,.65,.024,1.49,.025,'silver')


def fittings():
 batch('Interiors')
 # Prevent entry into parking ramp, lift, atrium and swimming pool voids.
 if f=='G':
  block(30,2.48,15.15,5.03,'vehicle ramp');block(27.53,21.825,10.05,5.35,'pool')
  for k in range(2):
   for y in (19.44,24.26):
    x=23.16+k*.65
    tube((x,y-.46,.093),(x,y-.46,.652),.04,'silver')
    tube((x,y-.46,.65),(x,y+.46,.65),.04,'silver')
    tube((x,y+.46,.65),(x,y+.46,.093),.04,'silver')
  for y in [19.04,24.62]:box(27.55,y,.082,10.6,.2,.104,'linen')
  for x in (22.38,32.67):box(x,21.8,.073,.18,5.72,.094,'linen')
  # Continuity of the terrace and vehicle columns in plan and first person.
  for x in (22.05,33.42,36.7):
   for y in (18.47,25.39):planter(x,y,.87)
  for x,y in [(52.97,7.98),(58.15,8.16),(53.25,16.52),(59,16.52),(46,26.73),(62.59,26.75),(58.46,22.28),(54.6,22.13),(66.81,16.81),(46.27,10.81)]:planter(x,y,1.25)
  for x in [54.8,58.65]:
   box(x,14.25,.031,3.51,2.78,.017,'rug')
   cyl(x,13.74,.69,.128,.256,'teal')
  for x in [55,57,59,61,63]:box(x,15.55,.031,.97,.028,.017,'trim')
  for x in [61.94,63.04,64.13]:block(x,11.05,.74,1,'rack')
  # Leave a route into the monitoring suite down the west side of its desk.
  desk(66.34,10.28,1.86,.72)
  desk(61.77,8.63,.88,.56)
  for x in [49.75,60.08]:desk(x,22.65,1.46,.62)
  for a,b in [(61.94,'IT   /   MDF'),(65.62,'CCTV')]:plaque(a,12.397,2.433,1.37,.306,b,pi,'green')
  for i in range(8):
   x=46.9+2.4*i
   for y in (9.1,13.3,16.8,21,25.63):
    if 13<y<18 and x>=60:continue
    ceiling(x,y)
  for x,y in [(47.4,20.5),(47.4,25.3),(52,20.5),(52,25.3),(56.4,20.5),(56.4,25.3),(61,25.3),(61,20.5)]:
   batch('Ceiling')
   cyl(x,y,3.468,.014, .1+1.11,'ink',6);cyl(x,y,2.78,.289,.327,'brass',14,.083);cyl(x,y,2.6,.246,.037,'lampwhite',14)
  batch('Ceiling')
  for i in range(3):
   x=54+i*1.51
   cyl(x,9.59,3.456,.018,1.2,'brass',6)
   cyl(x,9.59,2.809,.122,.35,'lampwhite',12)
   cyl(x,9.59,2.993,.122,.046,'brass',12)
  batch('Interiors')
  for x in (7.5,15,22.5,30,37.5):
   block(x,9,.43,.56,'column')
   box(x,9,.502,.44,.59,1.004,'stone')
  for x in [i*7.5 for i in range(10)]:
   for y in (.22,17.8):block(x,y,.55,.55,'column')
  for y in (7.5,):
   block(46.1,y,2.2,.18);block(58.39,y,18.4,.18)
  block(45,9.7,.18,4.4);block(45,22.97,.18,9.94)
  # New entrance through the southern lobby curtain wall.
  for x in (47.1,49.28):
   box(x,7.51,1.45,.103,.25,2.88,'ink')
  box(48.19,7.51,2.857,2.28,.23,.18,'ink')
  plaque(48.19,7.377,3.13,2.2,.369,'LOBBY',0,'green')
  for y in (9.4,12.4,22.6):
   for x in (53,57,60,64):box(x,y,.022,1.2,.018,.003,'trim')
 if f in ['B1','G']:
  for i in range(8):
   x=3.75+i*7.5
   for y in [2.3,9,15.93]:
    if x<7.5 and y>10 or x>44 or (y<5 and x>21):continue
    batch('Ceiling')
    box(x,y,rise[f]-.262,2.32,.222,.098,'steel')
    box(x,y,rise[f]-.316,2.27,.179,.017,'lampwhite')
  batch('Interiors')
  if f=='B1':
   # Retaining walls, with louvred vents on the long side.
   for x,y,w,d in [(33.75,0,67.5,.18),(0,9,.18,18),(24.09,18,41.82,.2),(45,23,.2,10),(56.25,28,22.5,.2),(67.5,14,.2,28)]:
    box(x,y,1.432,w,d,2.864,'stone')
   for i in range(14):
    x=3.4+i*4.62;box(x,.111,2.38,2.707,.052,.524,'ink')
    for j in range(4):box(x,.143,2.18+j*.119,2.667,.039,.028,'silver')
   for i in range(8):
    x=7.5+i*7.5
    if 44<x<53:continue
    block(x,12.92,.45,.45,'column')
    for j in range(3):box(x,12.92,.654+j*.221,.471,.47,.099,'honey')
   block(46.25,25.98,.79,1,'rack')
 if f in ('L1','L2'):
  # Repeat lights and guest wayfinding in the two wings.
  for n in range(1,32):
   x,y,sg,w=unitside(n)
   ceiling(x-.75,y+sg*1.77,r=.096)
   ceiling(x+.59,y+sg*1.64,r=.113)
   ceiling(x-.5,y+sg*5.17,r=.172)
  for i in range(18):ceiling(1.96+i*3.69,9.04,r=.128)
  for i in range(5):ceiling(47.54+i*4.35,19.06)
  for x in [53,56.3,60.22,64]:
   planter(x,12.32,.769)
  block(45.85,11.28,.771,1,'rack')
  for x in [53.62,57.5]:ceiling(x,14.21)
  for x in [4,31,44]:
   plaque(x,8.243,1.76,1.077,.26,'LIFT   >',pi,'green')
  for x in (64.6,66.94):planter(x,18.52,.967)
 if f=='L3':
  for x in [9,13,18,23,28,33,39.6,47,55,59,65]:
   for y in [2.39,6,10.8,14.1]:
    if x>=45 and y>13:continue
    ceiling(x,y)
  for x in (48,52,56,60,64):ceiling(x,24)
  for x in (6.92,9.06):
   for y in (2.02,15.97):planter(x,y,.846)
  block(48.38,10.12,.76,1,'rack')
  for x in (53.1,59.26,57.1):planter(x,16.12,1.32)
  for y in (1.84,16.05):
   for i in range(8):box(13.1+i*2.69,y,.024,.35,.025,.008,'brass')
  # Additional tread pair up to the podium.
  for i in range(2):box(10.352+i*.297,9,.09*(2-i),.304,2.1,.18*(2-i),'oak')
  for i in range(4):
   x=14.18+i*5.86
   for yy in [.18,17.82]:
    box(x,yy,1.28,2.18,.13,2.52,'walnut')
    for j in range(7):box(x+j*.304-.91,yy+.1*(1 if yy<1 else -1),1.32,.123,.094,2.4,'veneer')
 if f=='GT':
  block(47.35,-8.75,.76,1,'rack');ceiling(47.35,-10.55);ceiling(47.35,-12.73)
 if f=='R':
  for j in range(3):
   for i in range(3):block(55.2+i*4.44,22+j*2,3.94,1.65,'plant')
 for c in cores:
  if f not in c['levels']:continue
  x,y=local(c,-1.081,c['width']*.5)
  ceiling(x,y)
  orient=pi/2 if c['key']=='east' else 0
  # Brass direction chevrons imprinted on the landing.
  for lane,sign in [(.71,1),(2.13,-1)]:
   if sign>0 and f==c['levels'][-1] or sign<0 and f=='B1':continue
   for j in [-1,1]:
    a,b=local(c,-.711,lane+.19*j);u,v=local(c,-.71+.219*sign,lane)
    strip(a,b,u,v,.041,.016,.058,'teal')
  if c['key']=='east':plaque(51.36,17.895,1.69,1.34,.653,f+'   /   EAST',0,'green')
  else:plaque(3.28,16.85,1.62,1.31,.6,f+'   /   WEST',pi/2,'green')
 batch('Interiors')

# Attach each endpoint to its corresponding physical surface without changing an ID.
def supports():
 for a in equip:
  if a['floor']!=f:continue
  key=a['id'];kind=a['type'];x,z,y=a['origin'];y=-y;z-=levels[f]
  if not a.get('cable') and kind not in ('Guest lock reader','CCTV multiview display'):continue
  batch('Mount '+a['color'])
  if kind in ('Wi-Fi AP','Camera','Audio zone node'):
   if key.startswith(('G-Z09','GT-Z02','GT-Z03','GT-Z04')):label='Outdoor pole bracket'
   else:
    batch('Hangers '+a['color'])
    height=3.565 if key.startswith('G-Z08') else rise[f]-.215
    top=z+{'Wi-Fi AP':.056,'Camera':.094,'Audio zone node':.056}[kind]
    cyl(x,y,(top+height)/2,.031,max(.015,height-top)+.034,'silver',7)
    cyl(x,y,height-.024,.098,.055,'linen',10)
    label='Soffit mount'
  elif kind=='IPTV' and '-U' in key:
   box(x-.039,y,z,.089,.286,.291,'ink');label='Media wall'
  elif kind in ('IPTV','AV or signage'):
   # Anchored, twin-post signage stand.
   box(x,y+.025,.064,.789,.355,.119,'ink')
   for dx in [-.23,.23]:box(x+dx,y+.039,z*.49,.033,.074,z,'steel')
   box(x,y+.046,z,.765,.065,.115,'carbon');label='Display stand'
  elif kind=='Guest lock reader':
   sg=1 if a['roomId'].endswith('Z13') or int(a['roomId'][-2:])>=19 else -1
   box(x,y+sg*.042,1.095,.118,.057,2.173,'walnut');label='Latch jamb'
  elif kind=='Room gateway' and '-U' in key:
   box(x,y,.801,.207,.104,1.47,'wall');label='Gateway return'
  elif kind=='Room outlet' and '-U' in key:
   box(x-.024,y,.36,.077,.201,.69,'walnut');label='Desk chase'
  elif kind in ['Data outlet','Room outlet','Room gateway','BMS gateway','Door controller']:
   box(x,y+.034,z*.5,.094,.067,z+.014,'steel')
   box(x,y+.057,.046,.228,.183,.086,'dark')
   box(x,y+.029,z,.12,.048,.122,'slate')
   label='Surface pedestal'
  elif kind in ('IP phone','Security console','POS','Printer','NMS station'):
   # Lobby and gate phones use a freestanding telephone shelf.
   if a['roomId'] in ['G-Z11','L1-Z01','L1-Z06','L2-Z01','L2-Z06','B1-Z01','B1-Z05','GT-Z04']:
    box(x,y,.391,.144,.119,.762,'panel')
    box(x,y,.043,.298,.245,.084,'steel')
    box(x,y,.77,.385,.286,.05,'oak')
    label='Telephone stand'
   else:
    box(x,y,.773,.232,.188,.045,'walnut');label='Counter or desk'
  else:box(x,y+.055,z,.65,.14,.099,'steel');label='Wall bracket'
  a['mount']=label
 batch('Interiors')


# Cut the imported facade at the west return and the ground lobby entrance.
def cliptri(parts,rects):
 p,n,cols=parts;out=arrays()
 for i in range(0,len(p),36):
  vertices=list(struct.iter_unpack('<fff',p[i:i+36]))
  pieces=[vertices]
  for rect in rects:
   if any(max(v[k] for v in vertices)<l or min(v[k] for v in vertices)>h for k,(l,h) in enumerate(rect)):continue
   clipped=[]
   for polygon in pieces:
    inside=polygon
    for k,(l,h) in enumerate(rect):
     for sign,bound in [(1,l),(-1,h)]:
      if not inside:break
      keep=[];away=[]
      for index,v in enumerate(inside):
       u=inside[index-1];one=sign*(u[k]-bound);two=sign*(v[k]-bound)
       if (one<0)!=(two<0):
        t=one/(one-two)
        q=tuple(a+t*(b-a) for a,b in zip(u,v))
        keep.append(q);away.append(q)
       (keep if two>=0 else away).append(v)
      if len(away)>=3:clipped.append(away)
      inside=keep
   pieces=clipped
  for poly in pieces:
   for j in range(2,len(poly)):
    out[0].extend(struct.pack('<9f',*poly[0],*poly[j-1],*poly[j]))
    out[1].extend(n[i:i+36]);out[2].extend(cols[i//3:i//3+12])
 return out
def door_leaf(x,y,along,w):
 batch('Leaves')
 def part(dx,dz,wi,dep,ht,c,off=0):
  if along:box(x+dx,y+off,dz,wi,dep,ht,c)
  else:box(x+off,y+dx,dz,dep,wi,ht,c)
 part(0,1.1,w-.053,.044,2.18,'veneer')
 for j in [-1,1]:
  part(0,1.13,w-.18,.016,1.855,'panel',j*.024)
  part(.27*w,1.076,.082,.021,.228,'brass',j*.041)
  part(.2*w,1.065,.16,.067,.038,'brass',j*.072)
 batch('Interiors')
def adjust(items):
 # Move equipment clear of actual treads. Retain schedule coordinates alongside moved anchors.
 replacements={'G-Z11-C1':(3.96,16.75),'G-Z11-A1':(3.65,16.86),'G-Z11-T1':(4.83,15.12),
 'B1-Z01-C1':(4.31,16.92),'B1-Z01-A1':(3.39,16.53),'B1-Z01-T1':(4.77,15.01),
 'L3-Z04-C1':(4.1,16.8),'L1-Z01-C1':(4.06,16.92),'L2-Z01-C1':(4.06,16.92),
 'B1-Z09-A1':(47.62,19.95),'G-Z04-W1':(66.57,18.56),'G-Z04-C1':(66.02,18.56)}
 moved={}
 for a in items:
  if a['id'] in replacements or a['id'] in ['DISPLAY-1','DISPLAY-2']:
   x,n=replacements.get(a['id'],(a['origin'][0],-a['origin'][2]))
   a['scheduleOrigin']=a['origin'][:]
   # Lift the two CCTV displays clear of the door head.
   dy=.825 if a['id'].startswith('DISPLAY-') else 0
   dx=x-a['origin'][0];dz=-n-a['origin'][2];moved[a['id']]=(dx,dy,dz)
   for key in ('position','origin'):
    a[key][1]=round(a[key][1]+dy,5)
    a[key][0]=round(a[key][0]+dx,5);a[key][2]=round(a[key][2]+dz,5)
 return moved
moved=adjust(equip)
batches={};nav={'cores':cores,'levels':{},'coordinates':'X east, N north, heights relative to the indicated floor, metres','materials':{k:list(rgba(k)[:3]) for k in palette}}
for f in levels:
 layers=defaultdict(arrays);blocks=[];doors=[];signs=[]
 slabs();interiors();fittings();supports()
 for d in doors:door_leaf(*d)
 for nd in source['nodes']:
  if nd['extras']['level']!=f or 'saloon' not in nd['name']:continue
  m=nd['matrix'];w=1.86 if abs(m[0])>.5 else 4.44
  block(m[12],-m[14],w,6.30-w,'car')
 if f=='G':
  # A support for the pool terrace and the drive under the elevated wing.
  batch('Interiors')
  for x in (0,7.5,15,22.5,30,37.5,45,52.5,60,67.5):
   for y in (.22,17.8):
    if x==0 and y>12:continue
    batch('Partitions');box(x,y,.368,.532,.532,.736,'plaster')
    batch('FullHeight');box(x,y,2.441,.532,.532,3.41,'plaster')
  for x in (0,7.5,15,22.5,30,37.5):
   batch('Partitions');box(x,9,.368,.412,.541,.736,'plaster')
   batch('FullHeight');box(x,9,2.422,.412,.541,3.372,'plaster')
 if f=='B1':
  # Vehicle ramp volume slopes down from G. Protect its low end.
  block(33.6,2.52,8.1,5.08,'vehicle ramp')
 if f in ['L1','L2','L3','B1','G']:
  batch('FullHeight')
  box(1.62,19.27,rise[f]/2,2.98,.073,rise[f]-.15,'glass')
  for xx in (.12,1.61,3.1):box(xx,19.32,rise[f]/2,.078,.132,rise[f],'ink')
  box(1.6,18.56,rise[f]-.1,3.2,1.31,.2,'stone') if f=='L3' else None
 batches[f]=layers
 nav['levels'][f]=dict(blocks=blocks,doors=doors,signs=signs,ceiling=round(rise[f]-.214,4))
 print(f,'walls and obstacles',len(blocks),'doors',len(doors))
# Preserve every P01 asset's node index so exported IDs remain stable.
reuse={};repl={'slab and floor finishes':'Deck','interiors and fittings':'Interiors','walls and doors':'Partitions','upper partitions':'FullHeight'}
for nd in source['nodes']:
 name=nd['name'];meta=nd['extras'];f=meta['level'];m=nd['mesh']
 key=meta.get('assetId',name.split(' ')[0]);sub=repl.get(name[len(f)+1:])
 if name in ['G-Z08-W1 support','R-Z01-C1 support']:meta['layer']='Ceiling'
 if sub:
  meta['layer']=sub;nd['mesh']=emit(name,batches[f].pop(sub))
 else:
  if key in moved and ('assetId' in meta or 'pedestal' in name):
   dx,dy,dz=moved[key];nd['matrix'][12]+=dx;nd['matrix'][13]+=dy;nd['matrix'][14]+=dz
  if m not in reuse:
   parts=[getraw(m,k) for k in ['POSITION','NORMAL','COLOR_0']]
   if name.endswith('window bays and rain screen') and f in ('G','L1','L2','L3'):
    cuts=[[(-1,3.18),(-.1,5),(-19,-17.39)]]
    if f=='G':cuts.append([(47.088,49.24),(-.15,2.76),(-7.73,-7.2)])
    parts=cliptri(parts,cuts)
   if meta.get('endpoint') in moved:
    a=next(a for a in equip if a['id']==meta['endpoint'])
    batch('extensions');buf=arrays()
    x,z,n=a['origin'];u,v,mn=a['scheduleOrigin']
    tube((u,-mn,z-levels[f]),(x,-n,z-levels[f]),.018,'cyan',5)
    parts=[bytes(r)+bytes(q) for r,q in zip(parts,buf)]
   reuse[m]=emit(name,parts)
  nd['mesh']=reuse[m]
 addnode(nd)
for f,addons in batches.items():
 for group,b in addons.items():pack(f,group,b)
doc['buffers']=[dict(byteLength=len(blob))]
js=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
js+=b' '*(-len(js)%4)
header=struct.pack('<4sIII4s',b'glTF',2,len(js)+len(blob)+28,len(js),b'JSON')
with (public/'hotel.glb').open('wb') as handle:
 handle.write(header);handle.write(js);handle.write(struct.pack('<I4s',len(blob),b'BIN\0'));handle.write(blob)
for name,content in [('architecture',nav),('rooms',data),('equipment',equip)]:
 (public/(name+'.json')).write_text(json.dumps(content,indent=1,ensure_ascii=False),encoding='utf8')
print('P02',len(doc['nodes']),'nodes',len(blob),'geometry bytes')
