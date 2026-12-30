"""Build viewer coordinates and location data from the hotel guide and model."""
from pathlib import Path
from collections import defaultdict, Counter
import json,csv,fitz,math
base=Path(__file__).resolve().parents[1]
public=base/'public'
reg=list(csv.DictReader((base.parent/'Equipment register.csv').read_text(encoding='utf-8-sig').splitlines()))
src=json.loads((base.parents[1]/'work/Blender P01/placement.json').read_text())
bl=json.loads((base/'tools/anchors.json').read_text(encoding='utf8'))
pdf=fitz.open(public/'guide.pdf')
floors=[]
rooms=[]
devices=[]
def save(name,data):
 (public/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def pretty(s):return s.replace('IT suite proposal','IT suite').replace('Monitoring proposal','CCTV room').replace('Telecom provision','Telecom room').replace('Plant interface provision','Plant interface').replace('Conference seating','Conference seats')
data=[('B1','Basement',-3.06,'Parking and services',6),('G','Ground floor',0,'Reception and dining',7),('L1','First floor',4.25,'Guest accommodation',8),('L2','Second floor',7.31,'Guest accommodation',9),('L3','Third floor',10.37,'Events and penthouse',10),('R','Rooftop',13.43,'Plant and roof lobby',11),('GT','Gatehouse',0,'Access and traffic',12)]
def bay(n):
 if n<=18:return [round(67.5-3.75*(n-.5),3),4.075,3.75,8.15]
 if n<=27:return [round(7.5+37.5/9*(n-18.5),3),13.925,4.167,8.15]
 return [45+5.625*(n-27.5),24,5.625,8]
# X and northing, width and depth in metres. Areas are approximate navigation extents.
areas={
'G':[(55.58,9.48,5.6,3.8),(59.95,9.9,2.5,4.8),(55.7,13.65,6.2,4.1),(65.1,15.3,4.7,5.2),(49.46,23,8.8,9.7),(58.8,23,9.2,9.7),(65.5,23,4,9.8),(41,23,8,10),(27.55,21.8,11.2,5.9),(10,15.5,5,5),(3.75,15.5,7.5,5),(20.4,9.45,37,6.8),(63.5,3.49,7.7,6.9),(30,2.5,15,5),(48.75,14.95,7.5,6.1),(63.05,9.9,3.7,4.8),(66.17,9.9,2.54,4.8)],
'B1':[(3.75,15.5,7.5,5),(13,9.6,14,5.6),(28,7.76,12,5),(37.7,11.8,10,5.4),(48.75,14.95,7.5,6.1),(56.5,23,15,9.5),(59.4,11.5,11.5,6.3),(55.1,3.2,13,6),(46.25,23,2.5,10)],
'L1':[(3.75,15.55,7.5,4.9),(1.5,11.38,3,3.08),(10.5,9,19,1.7),(27.7,9,15.4,1.7),(40,9,9.2,1.7),(48.75,14.95,7.5,6.1),(57.4,11.03,9,3.5),(56.22,18.95,14.8,1.8),(46.34,10.88,2.68,2.05)],
'L3':[(9.2,9,7.7,15.8),(33.17,7.45,7.9,12.3),(35.5,14.8,3.3,3.4),(3.75,15.5,7.5,5),(2.6,6.5,5.2,13),(41,10.55,7.1,4.95),(56.1,12,7.1,7),(41.25,4,7.5,8),(48.75,4,7.5,8),(61.65,4,11.65,8),(49.4,18.93,8.7,1.8),(48.89,9.52,2.67,2.63),(56.25,23.95,22.5,8.1)]+[(x,y,7.4,7.2) for x in (13.4,22,30.4) for y in (13.5,4.6)],
'R':[(48.75,14.95,7.5,6.1),(53.4,15.92,2.45,2.7)],
'GT':[(47.35,-11,2.7,6),(57,-11,4.85,5.9),(51.83,-11,4.9,5.9),(47.35,-14.58,2.3,1)]}
areas['L2']=areas['L1']
major={'G':[1,5,16,17,9,4,10,12,7,8,14,11,15,13,3,2,6],'B1':[9,1,5,6,3,2,8],'L3':[1,13,10,9,12,8,7,5,3],'L1':[9,1,6,7,8],'L2':[9,1,6,7,8],'R':[1,2],'GT':[1,2,3,4]}
for f,name,h,subtitle,page in data:
 pageText=' '.join(pdf[page-1].get_text().split())
 floor={'id':f,'name':name,'elevation':h,'description':subtitle,'guidePage':page}
 floors.append(floor)
 for num,room,*_ in src['rooms'][f]:
  unit=num.startswith('U');n=int(num[1:]);key=f+'-'+num
  x,y,w,d=bay(n) if unit else areas[f][n-1]
  if not unit:assert room in pageText or room[:12] in pageText,(room,pageText)
  label='Unit '+str(n).zfill(2) if unit else pretty(room)
  if f=='L3' and n>=14:label+=' '+str(n-13)
  priority=55+(n%5) if unit else 99-major[f].index(n) if n in major[f] else 30
  rooms.append(dict(id=key,code=num,floor=f,name=label,sourceName=room,position=[x,h,-y],width=w,depth=d,priority=priority,guidePage=page,modelLabel=bl['labels'][key],category='Guest unit' if unit else 'Room or zone',proposed=True))
index={r['id']:r for r in rooms}
for row in reg:
 k=row['Asset ID'];f=row['Floor'];model=bl['assets'][k]
 aid=f+'-'+(row['Zone'] or {'L1':'Z09','L2':'Z09','B1':'Z09','G':'Z17' if k.startswith('DISPLAY') else 'Z16','GT':'Z01','L3':'Z12'}[f])
 assert aid in index
 assert math.dist([float(row['X m']),float(row['Z m']),-float(row['Y m'])],model['origin'])<.004
 entry=dict(id=k,type=row['Equipment type'],roomId=aid,room=row['Room'],floor=f,color=row['Colour'],position=model['position'],origin=model['origin'],node=model['node'],status=row['Status'])
 for a,b in [('Rack','rack'),('Unit','rackUnit'),('Panel','panel'),('Port','port'),('Cable','cable'),('VLAN','vlan'),('Mode','mode'),('Watts','watts'),('Connection','connection')]:
  if row[a]:entry[b]=int(row[a]) if a=='Watts' else row[a]
 devices.append(entry)
for r in rooms:r['assetIds']=[a['id'] for a in devices if a['roomId']==r['id']]
for f in floors:
 f['roomIds']=[r['id'] for r in rooms if r['floor']==f['id']]
 f['assetCount']=sum(a['floor']==f['id'] for a in devices)
save('rooms.json',{'name':'Three Seasons Hotel','revision':'P01','location':'Jesmondine, Lusaka','coordinates':'GLB world metres. X east, Y elevation, minus Z north. Room extents are indicative navigation areas.','floors':floors,'rooms':rooms})
save('equipment.json',devices)
print(len(floors),len(rooms),len(devices),Counter(a['color'] for a in devices))
