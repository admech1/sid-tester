# independent check of pcb.json: reads raw EasyEDA shapes only; clearance, connectivity vs schematic, pads vs library
import json,re,collections,math,lib as L
from shapely.geometry import *
from shapely.strtree import STRtree
from shapely import make_valid
d=json.load(open('pcb.json'));n=json.load(open('nets.json'));MM=.254
IT=[] # (layer,geom,net,label)
holes=[];edge=None;pads={};silk=[]
fl=lambda s:[float(v) for v in re.findall(r'-?\d+\.?\d*',s)]
def pts(s):
    v=fl(s);return [(v[i],v[i+1]) for i in range(0,len(v),2)]
CU=[1,2,21,22]
def shp(q,ref=''):
    f=q.split('~');k=f[0]
    if k=='TRACK':
        g=LineString(pts(f[4])).buffer(float(f[1])/2)
        l=int(f[2])
        if l in CU:IT.append((l,g,f[3],'track'))
        elif l==10:
            global edge;edge=Polygon(pts(f[4]))
        elif l==3:silk.append((g,ref))
    elif k=='SOLIDREGION' and f[1]=='3':silk.append((Polygon(pts(f[3])),ref))
    elif k=='VIA':
        c=Point(float(f[1]),float(f[2]))
        for l in CU:IT.append((l,c.buffer(float(f[3])/2),f[4],'via'))
        holes.append((c,float(f[5]),f[4]))
    elif k=='HOLE':holes.append((Point(float(f[1]),float(f[2])),float(f[3]),'HOLE'))
    elif k=='PAD':
        x,y,w,h=map(float,f[2:6]);c=Point(x,y);a=math.radians(float(f[11]))
        if f[1]=='ELLIPSE':g=c.buffer(w/2)
        elif f[1]=='OVAL':
            r=min(w,h)/2;e=abs(w-h)/2;u=(e,0) if w>h else (0,e);R=lambda p:(x+p[0]*math.cos(a)+p[1]*math.sin(a),y-p[0]*math.sin(a)+p[1]*math.cos(a));g=LineString([R((-u[0],-u[1])),R(u)]).buffer(r)
        else:g=Polygon(pts(f[10]))
        for l in(CU if f[6]=='11' else [int(f[6])]):IT.append((l,g,f[7],ref+'.'+f[8]))
        if float(f[9])>0:holes.append((c,float(f[9]),f[7]))
        pads[ref+'.'+f[8]]=(x,y,w,h,f[7],f[9])
    elif k=='TEXT' and f[7]=='3':
        for m in f[11].split('M')[1:]:silk.append((LineString(pts(m)).buffer(float(f[4])/2),'t:'+f[10]))
    elif k=='COPPERAREA':
        for i in json.loads(f[10]):
            i=['M'+r for r in i[0].split('M')[1:]]
            IT.append((int(f[2]),Polygon(pts(i[0])).buffer(0),f[3],'pour'))
    elif k=='CIRCLE':silk.append((Point(float(f[1]),float(f[2])).buffer(float(f[3])),ref))
libs={}
for q in d['shape']:
    if q.startswith('LIB'):
        p=q.split('#@$');h=p[0].split('~');a=h[3].split('`');a=dict(zip(a[::2],a[1::2]));libs[a['pre']]=(h,a)
        for z in p[1:]:shp(z,a['pre'])
    else:shp(q)
# 1 clearance
worst=9;bad=0;par=list(range(len(IT)))
def F(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for l in CU:
    ix=[i for i,t in enumerate(IT) if t[0]==l];T=STRtree([IT[i][1] for i in ix])
    for a,i in enumerate(ix):
        for b in T.query(IT[i][1],'dwithin',.17/MM):
            j=ix[b]
            if j<=i:continue
            A,B=IT[i],IT[j];D=A[1].distance(B[1])*MM
            if A[2]==B[2] and A[2]!='' and D==0:par[F(i)]=F(j)
            elif A[2]!=B[2] or A[2]=='':
                worst=min(worst,D);bad+=1
                if bad<10:print('clearance',round(D,3),A[2:],B[2:])
print('clearance violations under 0.17 mm:',bad)
# vias join layers
byp=collections.defaultdict(list)
for i,t in enumerate(IT):
    if t[3]=='via' or(t[3] not in('track','pour') and libs.get(t[3].split('.')[0]) and t[0] in CU):
        c=t[1].centroid;byp[(round(c.x,2),round(c.y,2),t[3])].append(i)
for v in byp.values():
    for i in v[1:]:par[F(i)]=F(v[0])
grp=collections.defaultdict(set)
for i,t in enumerate(IT):
    if t[3] not in('track','via','pour'):grp[F(i)].add(t[3])
G={frozenset(v) for v in grp.values() if len(v)>1};S={frozenset(v) for v in n['nets'].values() if len(v)>1}
print('nets on copper',len(G),'schematic',len(S),'match',len(G&S));
for a in S-G:print(' missing',sorted(a)[:6])
np={p for v in n['nets'].values() for p in v}
print('pads',len(pads),'net name errors',[p for k,v in n['nets'].items() for p in v if pads[p][4]!=k],'unexpected nets',[p for p,v in pads.items() if v[4] and p not in np])
# holes and edges
m=min((a[0].distance(b[0])-a[1]-b[1])*MM for i,a in enumerate(holes) for b in holes[:i]);print('min hole-hole wall %.3f mm'%m)
m=min(edge.exterior.distance(t[1])*MM for t in IT);print('min copper-edge %.3f'%m,'all inside',all(edge.contains(t[1]) for t in IT))
T=[t for t in IT if t[3]!='pour'];tr=STRtree([t[1] for t in IT]);hb=9
for c,r,nn in holes:
    for j in tr.query(c,'dwithin',r+.35/MM):
        if (IT[j][2]!=nn or nn=='') and IT[j][1].centroid.distance(c)>.5:hb=min(hb,(c.distance(IT[j][1])-r)*MM)
print('min hole-to-other-copper %.3f'%hb)
ptree=STRtree([t[1] for t in IT if t[3] not in('track','via','pour')]);tx=[(g,r) for g,r in silk if r.startswith('t:') or r==''];TT=STRtree([g for g,_ in silk]);print('silk text overlaps',{(r,silk[j][1]) for g,r in tx for j in TT.query(g,'intersects') if silk[j][1]!=r})
print('silk on pads',sum(len(ptree.query(g,'intersects')) for g,_ in silk))
# library orientation: rotate the library pads by the stored rotation (counter-clockwise) and compare
e=0
for r,(h,a) in libs.items():
    A=math.radians(float(h[4] or 0));X,Y=float(h[1]),float(h[2])
    for s,x,y,w,hh,nu in L.FT[a['package']][3]:
        if s=='TAB':x,y=-5.34,0
        u=(X+x*math.cos(A)+y*math.sin(A),Y-x*math.sin(A)+y*math.cos(A));e=max(e,math.hypot(u[0]-pads[f'{r}.{nu}'][0],u[1]-pads[f'{r}.{nu}'][1]))
print('max pad deviation from library %.4f mm'%(e*MM),'parts',len(libs))
j3,j4=libs['J3'][0],libs['J4'][0];print('header spacing %.3f mm'%((float(j4[1])-float(j3[1]))*MM), 'J3.1',[round((pads['J3.1'][0]-4000)*MM,2),round((pads['J3.1'][1]-3000)*MM,2)],'J4.1',[round((pads['J4.1'][0]-4000)*MM,2),round((pads['J4.1'][1]-3000)*MM,2)])
