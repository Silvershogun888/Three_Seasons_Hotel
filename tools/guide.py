"""Append illustrated web pages to the original P01 guide."""
from pathlib import Path
import io,json,os,shutil
import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader

root=Path(__file__).resolve().parents[1]
out=root/'public/guide.pdf'
original=Path(os.environ.get('HOTEL_GUIDE',root.parent/'Hotel visual guide.pdf'))
assert original.resolve()!=out.resolve()
assets=json.loads((root/'public/equipment.json').read_text(encoding='utf8'))
assert len([a for a in assets if 'scheduleOrigin' in a])==14
for name,suffix in [('Body',''),('Bold','b')]:
    fonts.registerFont(TTFont(name,'C:/Windows/Fonts/segoeui'+suffix+'.ttf'))
W,H=1230,851
navy,teal,grey,line,pale,gold='#102D45','#007975','#445F73','#CDDFE3','#EAF5F3','#B26523'
stream=io.BytesIO()
c=Canvas(stream,pagesize=(W,H),pageCompression=1)
titles=[];links=[]
def box(x,y,w,h,color,r=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
def txt(x,y,value,size=16,color=navy,bold=False,align='left'):
    face='Bold' if bold else 'Body'
    width=fonts.stringWidth(value,face,size)
    start=x-(width/2 if align=='center' else width if align=='right' else 0)
    assert start>0 and start+width<W and y<H,(start,width,value)
    c.setFont(face,size);c.setFillColor(HexColor(color))
    c.drawString(start,H-y,value)
def para(x,y,value,w,size=16,leading=24,maxlines=5):
    row='';rows=[]
    for word in value.split():
        new=(row+' '+word).strip()
        if row and fonts.stringWidth(new,'Body',size)>w:
            rows.append(row);row=word
        else:row=new
    rows.append(row)
    assert len(rows)<=maxlines,(rows,value)
    for i,row in enumerate(rows):txt(x,y+leading*i,row,size,grey)
def photo(name,x,y,w):
    pic=ImageReader(str(root/'checks'/('p02-'+name+'.png')))
    iw,ih=pic.getSize();h=w*ih/iw
    box(x-1,y-1,w+2,h+2,line,3)
    c.drawImage(pic,x,H-y-h,width=w,height=h)
def link(x,y,w,h,page):
    links.append((len(titles)+19,(x,y,x+w,y+h),page-1))
def start(section,title):
    titles.append(title)
    box(0,0,10,H,teal)
    txt(44,40,'THREE SEASONS   /   JESMONDINE     +     '+section.upper(),13,teal,True)
    txt(1182,40,'HOTEL EXPLORER     /     P02',13,grey,True,'right')
    txt(43,88,title,35,navy,True)
    box(43,107,1140,1,line)
    box(43,799,1140,1,line)
    txt(44,825,'HOTEL   ICT      /      WEB WALKTHROUGH     •     PROPOSED LOCATIONS',12,grey,True)
    if len(titles)>1:
        txt(997,825,'Back to contents    /    21',13,teal,True,'right')
        link(831,804,176,30,21)
    txt(1183,825,'GUIDE     /     '+str(20+len(titles)),12,grey,True,'right')
def note(x,y,n,heading,body,w):
    txt(x,y,n,18,teal,True)
    txt(x+37,y,heading,19,navy,True)
    para(x+37,y+28,body,w-37,16,23,5)
def pair(a,b,title1,title2,body1,body2):
    for x,name,title,body in [(44,a,title1,body1),(627,b,title2,body2)]:
        photo(name,x,137,554)
        txt(x,535,title,21,navy,True)
        para(x,567,body,546,16,24,5)
def highlight(y,heading,body):
    box(43,y,1140,778-y,pale,8)
    txt(63,y+32,heading,18,teal,True)
    para(249,y+32,body,907,16,23,3 if y<690 else 2)

start('Interactive model','Explore the hotel in 3D')
photo('plan',44,137,687)
txt(45,617,'G     /     Ground floor with both stair lobbies highlighted',16,teal,True)
note(760,159,'01','Open the viewer','Run Start Hotel Explorer.cmd in the extracted app folder. Open the address it shows in Chrome or Edge. Leave the terminal open.',422)
note(760,302,'02','Choose a view','Floor plan isolates one level. Top looks straight down. Orbit lets you tilt the plan. Building and Exploded show how the floors relate.',422)
note(760,446,'03','Find a room','Press / and enter a room name, code or asset ID. Select a result and choose Walk here. For a quick tour, try L1-U01 or G-Z16.',422)
para(761,588,'On the plan, drag to orbit, pinch or scroll to zoom and use two fingers or right-drag to pan.',418,15,22,3)
for i,(n,title,topic) in enumerate([(22,'Take the stairs','Manual and guided routes'),(23,'Explore the rooms','Layouts and finishes'),(24,'Inspect equipment','CCTV and IT suite'),(25,'Review the design','Source drawings and changes')]):
    x=44+i*287
    box(x,671,276,105,pale,8)
    txt(x+17,699,'PAGE     /     '+str(n),12,teal,True)
    txt(x+17,731,title,19,navy,True)
    txt(x+17,758,topic,14,grey)
    link(x,671,276,105,n)
c.showPage()

start('Movement','Walk up and down the stairs')
photo('east-entry',44,136,592)
txt(44,552,'EAST STAIR     /     Looking up from the ground floor',15,teal,True)
txt(677,156,'Routes and floor heights',21,navy,True)
txt(678,190,'LEVEL',12,grey,True)
txt(1009,190,'DATUM',12,grey,True,'right')
txt(1089,190,'EAST',12,teal,True,'center')
txt(1160,190,'WEST',12,gold,True,'center')
for i,(level,height) in enumerate([('R     Rooftop','+13.43 m'),('03   Third floor','+10.37 m'),('02   Second floor','+7.31 m'),('01   First floor','+4.25 m'),('G     Ground floor','0.00 m'),('B1   Basement','−3.06 m')]):
    y=222+i*45
    box(676,y+13,339,1,line)
    txt(678,y,level,16,navy,True)
    txt(1009,y,height,16,grey,False,'right')
    for j,clr in enumerate([teal,gold]):
        x=1089+j*71
        if i<j:continue
        if i>j:box(x-2,y-50,4,45,clr)
        box(x-7,y-12,14,14,clr,7)
para(677,493,'The ground-to-first climb has 25 risers. The other climbs have 18. The model uses a 170 mm rise and a 300 mm going. Only the east stair reaches the roof.',494,16,23,4)
box(44,581,1139,1,line)
note(44,619,'01','Guided route','Choose Stairs or a stair label. Pick Up to or Down to. The camera climbs, turns at the landing and enters the next lobby.',363)
note(429,619,'02','Manual route','Choose Walk from landing. Move with WASD, arrows or the pad. Drag to look. Turn around the central rail on the flat landing.',365)
note(814,619,'03','Take control','Use Take over, drag or press a movement key. The green arrow tracks your heading. Exit walk returns to the current floor plan.',366)
c.showPage()

start('Accommodation','From the corridor to a guest room')
pair('corridor','bedroom','L1-Z04     /     Central passage','L1-U01     /     Unit 01',
    'Search for L1-Z04 to start in the first-floor passage. Follow the carpet runner and room plaques. Approach the centre of a doorway to open it. The door closes after you move away.',
    'Enter L1-U01 to see the bed, reading lamp, curtain folds, timber media panel and desk. Turn back towards the entrance to inspect the wardrobe and bathroom. The two accommodation floors each show 31 units.')
highlight(693,'Find your position','The map stays north-up while the green arrow turns with you. Use Exit walk, then Top, to compare the room with the entire floor. The original floor keys are on pages 8 and 9.')
c.showPage()

start('Equipment','Inspect the IT suite and CCTV room')
pair('rack','cctv','G-Z16     /     IT suite','G-Z17     /     CCTV monitoring',
    'Use Walk here to see the cabinets. Return to the plan and choose Assets to inspect a device. For a wired endpoint, check the switch and port, then use Locate to find its serving switch.',
    'The two displays sit above the doorway, clear of the opening. The desk supports the operator consoles and phone. Ceiling devices appear in Walk and Building. Equipment pins locate these devices in the cutaway plan.')
for i,(name,color) in enumerate([('Network','#2862C7'),('Wireless','#078353'),('CCTV','#D53F52'),('Access control','#D46B1C'),('Servers','#8552B8'),('Cabling','#008BA2')]):
    x=47+i*190
    box(x,692,19,19,color,4);txt(x+29,707,name,16,navy,True)
para(45,752,'Open Layers to switch systems, cable trays and drops on or off. See page 4 for the fibre branches and page 20 for installation checks.',1138,15,22,2)
c.showPage()

start('Coordination','Drawing references and model changes')
photo('first-plan',44,137,514)
txt(45,503,'01     /     First floor in plan view',17,teal,True)
para(45,534,'The accommodation layout follows the architectural plans. The design brief describes a 100-room hotel. The web model shows 31 units on each of the first two floors plus the penthouse. Confirm the room schedule with the architect.',511,16,24,6)
txt(596,157,'How to compare the drawings',21,navy,True)
para(596,190,'Use DOC-20261123-WA0005.pdf, pages 6–11, 14 and 17. Compare the plan outlines, landings and section heights with the model. The web version adds openings, rails, finishes, room fittings and a walking surface.',581,16,24,5)
txt(596,319,'Equipment position changes',21,navy,True)
para(596,351,'Fourteen visual anchors moved to avoid stairs, an open void or a doorway. Each keeps its original scheduleOrigin in equipment.json. All 607 equipment IDs and 456 switch port assignments are retained.',578,16,24,5)
for i,(area,items) in enumerate([
    ('Basement','B1-Z01-A1, B1-Z01-C1, B1-Z01-T1, B1-Z09-A1'),
    ('Ground','G-Z11-A1, G-Z11-C1, G-Z11-T1, G-Z04-W1, G-Z04-C1'),
    ('Upper floors','L1-Z01-C1, L2-Z01-C1, L3-Z04-C1'),
    ('CCTV room','DISPLAY-1, DISPLAY-2')]):
    y=475+i*40
    box(596,y-21,582,1,line)
    txt(596,y,area,14,teal,True);txt(718,y,items,14,grey)
highlight(677,'Scope of P02','Pages 1–20 document the original Blender study. Pages 21–25 show the web revision. Finishes, mounts, service partitions and door motion are illustrative. Lifts are static. Confirm the routes, clearances and final positions against coordinated site drawings before installation.')
c.showPage()
c.save()
with fitz.open(original) as pdf, fitz.open(stream=stream.getvalue(),filetype='pdf') as insert:
    assert len(pdf)==20 and len(insert)==5
    toc=pdf.get_toc()
    pdf.insert_pdf(insert)
    page=pdf[0]
    r=fitz.Rect(47,33,459,82)
    page.draw_rect(r,fill=(.035,.36,.34),color=None)
    page.insert_text((65,64),'P02     /     Open the interactive viewer guide     >     21',fontname='hebo',fontsize=15,color=(1,1,1))
    links.append((0,r,20))
    for i,rect,destination in links:
        pdf[i].insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(rect),'page':destination,'to':fitz.Point(0,0)})
    pdf.set_toc(toc+[[1,'Hotel Explorer  /  '+t,21+i] for i,t in enumerate(titles)])
    pdf.set_metadata({**pdf.metadata,'title':'Three Seasons Hotel | Visual guide and interactive walkthrough P02'})
    pdf.save(out,garbage=2,deflate=True)
with fitz.open(out) as doc:
    assert len(doc)==25 and len(doc.get_toc())==len(toc)+5
    assert any(l.get('page')==20 for l in doc[0].get_links())
    assert all(l.get('page') in range(20,25) for p in list(doc)[20:] for l in p.get_links())
    for i in [0,20,21,22,23,24]:
        doc[i].get_pixmap(matrix=fitz.Matrix(.55,.55)).save(str(root/'checks'/f'guide-{i+1}.png'))
shutil.copyfile(out,root.parent/'Hotel visual guide - P02.pdf')
print('Verified 25 pages, bookmarks and internal links')
