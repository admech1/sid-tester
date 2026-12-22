import pcbnew as K,json,math,lib as L,board as B,sys
from shapely.geometry import Polygon,LineString,Point,box,MultiLineString
from shapely.ops import unary_union
from shapely.affinity import translate
from HersheyFonts import HersheyFonts
b=K.LoadBoard(sys.argv[1]);OX=OY=50
hf=HersheyFonts();hf.load_default_font('futural')
f4=lambda v:('%.4f'%v).rstrip('0').rstrip('.')
rx=lambda x:4000+(x-OX)/.254; ry=lambda y:3000+(y-OY)/.254
_g=[0]
def gid():_g[0]+=1;return 'gge%d'%_g[0]
XY=lambda x,y:f'{f4(rx(x))} {f4(ry(y))}'
d=json.load(open('nets.json'));src=json.load(open('sch.json'))
ATT={}
for s in src['schematics']:
    for q in s['dataStr']['shape']:
        if q.startswith('LIB~'):
            f=q.split('~');a=f[3].split('`');a=dict(zip(a[::2],a[1::2]));ATT[a['pre']]=(a,f)
def strokes(t,x,y,h,rot=0,anchor='m'):
    """h = cap height mm; returns list of polylines centred on x,y"""
    hf.normalize_rendering(h*1.0)
    P=[list(p) for p in hf.strokes_for_text(t)]
    P=[[(a,-c) for a,c in p] for p in P if len(p)>1]
    xs=[a for p in P for a,_ in p];ys=[c for p in P for _,c in p]
    s=h/ (HC) if HC else 1
    cx=(min(xs)+max(xs))/2 if anchor=='m' else min(xs);cy=(min(ys)+max(ys))/2
    r=math.radians(rot);o=[]
    for p in P:o.append([(x+((a-cx)*math.cos(r)+(c-cy)*math.sin(r))*s,y+(-(a-cx)*math.sin(r)+(c-cy)*math.cos(r))*s) for a,c in p])
    return o
HC=0;hf.normalize_rendering(1.0);_p=[c for p in hf.strokes_for_text('H') for _,c in p];HC1=max(_p)-min(_p)
HC=HC1  # cap height for a nominal height of 1
def S(t,x,y,h,rot=0,anchor='m'):
    global HC;HC=HC1*h;return strokes(t,x,y,h,rot,anchor)
pathof=lambda P:' '.join('M '+' L '.join(XY(*q) for q in p) for p in P)
# collect geometry
def poly(ps):
    o=ps.Outline(0);return Polygon([(o.CPoint(i).x/1e6,o.CPoint(i).y/1e6) for i in range(o.PointCount())])
padg=[];parts={}
for fp in b.GetFootprints():
    r=fp.GetReference();ps=[]
    for p in fp.Pads():
        g=poly(p.GetEffectivePolygon()) if p.GetAttribute()!=K.PAD_ATTRIB_NPTH else Point(p.GetPosition().x/1e6,p.GetPosition().y/1e6).buffer(1.6)
        ps.append((p,g));padg.append(g)
    parts[r]=(fp,ps)
PADU=unary_union(padg).buffer(.18)
via=[(t.GetPosition().x/1e6,t.GetPosition().y/1e6) for t in b.GetTracks() if t.Type()==K.PCB_VIA_T]
VIAU=unary_union([Point(v).buffer(.17) for v in via])
silk={};free=[];SM=[]
def W(fp,u,v):
    a=math.radians(fp.GetOrientationDegrees());p=fp.GetPosition();return p.x/1e6+u*math.cos(a)+v*math.sin(a),p.y/1e6-u*math.sin(a)+v*math.cos(a)
for r,(fp,ps) in parts.items():
    if r.startswith('MH'):continue
    f=L.FT[d['pk'][r][0]];l,w=f[1]/2,f[2]/2;pk=d['pk'][r][0];ln=[]
    if pk[:5] in('C0603','R0603','C0805','C1206','L0805'):  # two short lines along the body, between the pads
        ln=[[(-l,-w),(l,-w)],[(-l,w),(l,w)]]
    else:ln=[[(-l,-w),(l,-w),(l,w),(-l,w),(-l,-w)]]
    if r in('J3','J4'):ln=[[(-13.97,0),(-13.97,.01)]]
    if r=='J1':ln=[[(-10.2,-1.3),(10.2,-1.3),(10.2,1.3),(-10.2,1.3),(-10.2,-1.3)]]
    if r=='J2':ln=[[(-26.5,-11),(26.5,-11),(26.5,11),(-26.5,11),(-26.5,-11)]]
    P1=[p for p in f[3] if p[5]=='1'][0];x1,y1=P1[1]*.254,P1[2]*.254
    k=r.rstrip('0123456789')
    if val:=ATT[r][0]['Value']:
        if val in('B5819W','1N4148WS'):ln.append([(-l+.45,-w),(-l+.45,w)]);ln.append([(-l+.6,-w),(-l+.6,w)])
        if val in('RED','YELLOW'): # bar outside the cathode pad
            c=[p for p in f[3] if p[5]==('1' if val=='RED' else '2')][0];e=c[1]*.254+math.copysign(c[3]*.127+.3,c[1]);ln.append([(e,-.75),(e,.75)]);ln.append([(e+math.copysign(.12,e),-.75),(e+math.copysign(.12,e),.75)])
        if 'tant' in val: e=-(6.024+3.012)*.254-.6;ln+=[[(e-.35,0),(e+.35,0)],[(e,-.35),(e,.35)]]
    g=MultiLineString([[W(fp,*q) for q in p] for p in ln]).difference(PADU);dots=[]
    if k in('U','Q','RN') or val=='BAV99':
        w1,h1=P1[3]*.127,P1[4]*.127
        for u,v in((x1-math.copysign(0,1),y1+math.copysign(h1+.38,y1)),(x1+math.copysign(w1+.38,x1),y1),(x1-w1-.38,y1)):
            q=W(fp,u,v)
            if Point(q).buffer(.2).disjoint(PADU):dots.append(q);break
    silk[r]=([list(x.coords) for x in (g.geoms if hasattr(g,'geoms') else [g]) if x.length>.15],dots);SM+=[LineString(x).buffer(.08) for x in silk[r][0]]+[Point(q).buffer(.2) for q in dots]
# free text first (fixed), then reference text by search
def T(t,x,y,h,rot=0):
    P=S(t,x+OX,y+OY,h,rot);free.append((t,x+OX,y+OY,h,rot,P));u=unary_union([LineString(p).buffer(h*.08+.05) for p in P]);SM.append(box(*u.bounds));return u
fts=[('SID CHIP TESTER 0.2',50,90.2 if 0 else 60.5,1.2,0)]
KEEP=[]
def F(*a):
    u=T(*a);bb=box(*u.bounds)
    if bb.intersects(PADU):print('text over pad',a)
    if not bb.within(box(50.4,50.4,149.6,141.6)):print('off board',a)
F('SID CHIP TESTER',16.5,3.2,1.6);F('REV 0.2A  2026-12-22',16.5,6,1.0)
SOL=[];LIN=[]
def solid(*p):
    p=[(x+OX,y+OY) for x,y in p];g=Polygon(p);assert g.disjoint(PADU),p;SOL.append(p);SM.append(g.buffer(.1))
def line(*p,w=.2):
    g=LineString([(x+OX,y+OY) for x,y in p]).difference(PADU)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):LIN.append((list(q.coords),w));SM.append(q.buffer(w/2+.05))
def up(x,y,w,h):solid((x,y),(x+w/2,y+h*.55),(x+w*.2,y+h*.55),(x+w*.2,y+h),(x-w*.2,y+h),(x-w*.2,y+h*.55),(x-w/2,y+h*.55))
def left(x,y,w,h):solid((x,y),(x+w*.55,y-h/2),(x+w*.55,y-h*.2),(x+w,y-h*.2),(x+w,y+h*.2),(x+w*.55,y+h*.2),(x+w*.55,y+h/2))
# STM module: outline, USB connector at the board edge, marks beside it that stay visible when it is plugged in
line((35.93,.6),(35.93,35.86),(64.07,35.86),(64.07,.6),w=.25)
line((45.5,.6),(45.5,7.8),(54.5,7.8),(54.5,.6),w=.25);up(50,.8,3.4,3.6);F('USB',50,6.1,1.9)
F('WeAct G431/G474 SHORT',50,11,.9)
for x in(29.3,70.7):up(x,.8,3.4,3.6);F('USB',x,6.1,1.7)
F('VCC',34.1,6.53,.9);F('GND',34.1,9.07,.9);F('3V3',65.9,6.53,.9);F('GND',65.9,9.07,.9)
F('VCC SIDE',41.6,38.5,.9);F('3V3 SIDE',58.4,38.5,.9)
# SID: chip outline with notch, pin 1 mark, and marks right of the socket that stay visible with a chip in it
N=[(76.75,74+1.6*math.cos(t*math.pi/12)) for t in range(13)];N=[(76.75-1.6*math.sin(t*math.pi/12),74+1.6*math.cos(t*math.pi/12)) for t in range(13)]
line((76.75,75.6),(76.75,80.2),(40.25,80.2),(40.25,67.8),(76.75,67.8),(76.75,72.4),w=.25);line(*N,w=.25)
solid((75,68.4),(76,70.1),(74,70.1))
F('SID 6581 / 8580',57.5,74,2.0);F('1',78,66.4,1.4);F('28',78,81.6,1.2);F('14',39,66.4,1.0);F('15',39,81.6,1.0)
left(85.9,66.4,4.2,3.4);F('PIN 1',94.9,66.4,1.7)
left(85.9,74,4.2,3.4);F('NOTCH',94.9,72.9,1.5);F('THIS END',94.9,75.4,1.1)
F('RED LED ON:',13.5,76,1.2);F('DO NOT INSERT',13.5,78.3,1.2);F('OR REMOVE CHIP',13.5,80.6,1.2)
for i,t in enumerate(['3V3','GND','5VA','AUD','MCK','BCK','LRC','DAT']):
    p=[p for p in parts['J1'][0].Pads() if p.GetNumber()==str(i+1)][0].GetPosition();F(t,p.x/1e6-50+3.3,p.y/1e6-50,.9)
TR=STR=None
body={r:unary_union([g for _,g in ps]).envelope for r,(fp,ps) in parts.items()}
miss=[];REF={}
occupied=list(SM)
for r in sorted(parts,key=lambda r:-body[r].area):
    if r.startswith('MH'):continue
    x0,y0,x1,y1=body[r].bounds;cx,cy=(x0+x1)/2,(y0+y1)/2;best=None
    if r in('J2',):REF[r]=S(r,35.2+OX,74+OY,1.2);occupied.append(MultiLineString(REF[r]).envelope.buffer(.1));continue
    for h in(.8,.7):
        for rot in(0,90):
            P=S(r,0,0,h,rot);u=MultiLineString(P).buffer(.08);a0,b0,a1,b1=u.bounds;hw,hh=(a1-a0)/2,(b1-b0)/2
            for gap in(.22,.35,.5,.8,1.1,1.5):
                C=[]
                for t in(0,.5,-.5,1,-1):
                    C+=[(cx+t*(x1-x0)/2,y0-gap-hh),(cx+t*(x1-x0)/2,y1+gap+hh),(x0-gap-hw,cy+t*(y1-y0)/2),(x1+gap+hw,cy+t*(y1-y0)/2)]
                for i,(x,y) in enumerate(C):
                    bb=box(x-hw,y-hh,x+hw,y+hh)
                    if not bb.within(box(50.5,50.5,149.5,141.5)) or bb.intersects(PADU):continue
                    if any(bb.intersects(o) for o in occupied):continue
                    sc=gap*3+(.8-h)*4+(.3 if rot else 0)+i*.02+bb.intersection(VIAU).area*3
                    if best is None or sc<best[0]:best=(sc,x,y,h,rot)
            
    if not best:miss.append(r);continue
    _,x,y,h,rot=best;REF[r]=S(r,x,y,h,rot);u=MultiLineString(REF[r]);occupied.append(u.envelope.buffer(.08))
    REF[r]=(REF[r],x,y,h,rot)
print('refs placed',len(REF),'no room',miss)
# ---- EasyEDA shapes
LY={K.F_Cu:1,K.B_Cu:2,K.In1_Cu:21,K.In2_Cu:22}
sh=[]
w,h,rr=100,92,1.5
q=lambda x,y:XY(x+OX,y+OY)
arc=lambda x,y:f'A {f4(rr/.254)} {f4(rr/.254)} 0 0 1 {q(x,y)}'
n=16;pts=[]
for cx,cy,a0 in((rr,rr,180),(w-rr,rr,270),(w-rr,h-rr,0),(rr,h-rr,90)):
    pts+=[(cx+rr*math.cos(math.radians(a0+90*i/8)),cy+rr*math.sin(math.radians(a0+90*i/8))) for i in range(9)]
sh.append('TRACK~1~10~~'+' '.join(q(*p) for p in pts+[pts[0]])+f'~{gid()}~0')
for x,y in((4,4),(96,4),(4,88),(96,88)):sh.append(f'HOLE~{f4(rx(x+OX))}~{f4(ry(y+OY))}~{f4(1.6/.254)}~{gid()}~0')
def text(kind,t,x,y,h,rot,P,gap=''):
    A=math.radians(rot);xs=[(q[0]-x)*math.cos(A)-(q[1]-y)*math.sin(A) for p in P for q in p];u=min(xs);v=h/2;x,y=x+u*math.cos(A)+v*math.sin(A),y-u*math.sin(A)+v*math.cos(A)
    return f'TEXT~{kind}~{f4(rx(x))}~{f4(ry(y))}~{f4(max(.13,h*.15)/.254)}~{rot}~0~3~~{f4(h/.254*1.25)}~{t}~{pathof(P)}~~{gid()}~~0'
pnet={}
for r,(fp,ps) in parts.items():
    if r.startswith('MH'):continue
    a,f=ATT[r];a=dict(a);a.pop('name',None);pu,uu=f[7],f[8];pos=fp.GetPosition();x,y=pos.x/1e6,pos.y/1e6;rot=fp.GetOrientationDegrees()%360
    head=f'LIB~{f4(rx(x))}~{f4(ry(y))}~'+'`'.join(f'{k}`{v}' for k,v in a.items())+f'~{f4(rot) if rot else ""}~~{gid()}~1~~~0~~yes~~';o=[head]
    for ln in silk[r][0]:o.append('TRACK~0.6~3~~'+' '.join(XY(*c) for c in ln)+f'~{gid()}~0')
    for c in silk[r][1]:o.append(f'CIRCLE~{f4(rx(c[0]))}~{f4(ry(c[1]))}~0.35~0.7~3~{gid()}~0~~')
    for p,g in ps:
        pp=p.GetPosition();sz=p.GetSize();cx,cy=pp.x/1e6,pp.y/1e6;net=p.GetNetname();num=p.GetNumber();tht=p.GetAttribute()==K.PAD_ATTRIB_PTH
        sp=p.GetShape();ty={K.PAD_SHAPE_RECT:'RECT',K.PAD_SHAPE_OVAL:'OVAL',K.PAD_SHAPE_CIRCLE:'ELLIPSE'}.get(sp,'POLYGON')
        sw,shh=sz.x/254e3,sz.y/254e3;pt=''
        if ty=='POLYGON':
            pt=' '.join(XY(*W(fp,u*.254,v*.254)) for u,v in B.TAB);sw,shh=21.17,7.48
        elif ty=='RECT':
            A=math.radians(p.GetOrientationDegrees());pt=' '.join(XY(cx+u*math.cos(A)+v*math.sin(A),cy-u*math.sin(A)+v*math.cos(A)) for u,v in((-sw*.127,-shh*.127),(sw*.127,-shh*.127),(sw*.127,shh*.127),(-sw*.127,shh*.127)))
        o.append(f'PAD~{ty}~{f4(rx(cx))}~{f4(ry(cy))}~{f4(sw)}~{f4(shh)}~{11 if tht else 1}~{net}~{num}~{f4(p.GetDrillSize().x/508e3) if tht else 0}~{pt}~{f4(p.GetOrientationDegrees()%360)}~{gid()}~0~~Y~0~{"0" if tht else "0"}~0.2~{f4(rx(cx))},{f4(ry(cy))}')
    if r in REF:
        R=REF[r];R=R if isinstance(R,tuple) else (R,35.2+OX,74+OY,1.2,0);o.append(text('P',r,R[1],R[2],R[3],R[4],R[0]))
    else:o.append(f'TEXT~P~{f4(rx(x))}~{f4(ry(y))}~0.6~0~0~3~~4~{r}~~none~{gid()}~~0')
    sh.append('#@$'.join(o))
for t,x,y,hh,rot,P in free:sh.append(text('L',t,x,y,hh,rot,P))
for p in SOL:sh.append('SOLIDREGION~3~~M '+' L '.join(XY(*q) for q in p)+f' Z~solid~{gid()}~~~~0')
for p,w_ in LIN:sh.append(f'TRACK~{f4(w_/.254)}~3~~'+' '.join(XY(*q) for q in p)+f'~{gid()}~0')
for t in b.GetTracks():
    a,c=t.GetStart(),t.GetEnd()
    if t.Type()==K.PCB_VIA_T:sh.append(f'VIA~{f4(rx(a.x/1e6))}~{f4(ry(a.y/1e6))}~{f4(t.GetWidth()/254e3)}~{t.GetNetname()}~{f4(t.GetDrillValue()/508e3)}~{gid()}~0')
    else:sh.append(f'TRACK~{f4(t.GetWidth()/254e3)}~{LY[t.GetLayer()]}~{t.GetNetname()}~{XY(a.x/1e6,a.y/1e6)} {XY(c.x/1e6,c.y/1e6)}~{gid()}~0')
m=.35;ol=f'M {q(m,m)} L {q(w-m,m)} L {q(w-m,h-m)} L {q(m,h-m)} Z'
for z in b.Zones():
    if z.GetIsRuleArea():continue
    l=z.GetLayer();ps=z.GetFilledPolysList(l);isl=[]
    for i in range(ps.OutlineCount()):
        oo=ps.Outline(i);P=[(oo.CPoint(j).x/1e6,oo.CPoint(j).y/1e6) for j in range(oo.PointCount())]
        if Polygon(P).buffer(0).area<.05:continue
        isl.append(['M '+' L '.join(XY(*c) for c in P)+' Z'])
    sh.append(f'COPPERAREA~0.5~{LY[l]}~GND~{ol}~{f4(.2/.254)}~solid~{gid()}~spoke~none~'+json.dumps(isl,separators=(',',':'))+f'~0~{z.GetZoneName()}~1~1~0~0~yes~{f4(.4/.254)}')
lay=json.load(open('layers.json'))
D={'head':{'docType':'3','editorVersion':'6.5.51','newgId':True,'c_para':{},'x':'4000','y':f4(ry(142)),'hasIdFlag':True,'importFlag':0,'transformList':''},
'canvas':f'CA~1000~1000~#000000~yes~#FFFFFF~10~1000~1000~line~0.5~mm~1~45~visible~0.5~4000~{f4(ry(142))}~1~yes','layers':lay['layers'],'objects':lay['objects'],
'BBox':{'x':4000,'y':3000,'width':w/.254,'height':h/.254},'preference':{'hideFootprints':'','hideNets':''},
'DRCRULE':{'Default':{'trackWidth':.7874,'clearance':.7087,'viaHoleDiameter':2.3622,'viaHoleD':1.1811},'isRealtime':True,'isDrcOnRoutingOrPlaceVia':False,'checkObjectToCopperarea':True,'showDRCRangeLine':True},'netColors':[],'shape':sh}
json.dump(D,open('pcb.json','w'),ensure_ascii=False,separators=(',',':'));print('shapes',len(sh))
