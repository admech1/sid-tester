# maze.py in out net x0 y0 x1 y1 width : connect two points of a net, 3 signal layers, 0.1 mm grid
import pcbnew as K,sys,heapq,math
from shapely.geometry import Point,LineString,Polygon,box
from shapely.strtree import STRtree
from shapely.prepared import prep
b=K.LoadBoard(sys.argv[1]);net=sys.argv[3];x0,y0,x1,y1,w=map(float,sys.argv[4:9]);CL=.185;VR=.3
LY=[K.F_Cu,K.In2_Cu,K.B_Cu];ob={l:[] for l in LY};own={l:[] for l in LY};allv=[]
def poly(ps):
    o=ps.Outline(0);return Polygon([(o.CPoint(i).x/1e6,o.CPoint(i).y/1e6) for i in range(o.PointCount())])
for f in b.GetFootprints():
    for p in f.Pads():
        g=poly(p.GetEffectivePolygon()) if p.GetAttribute()!=K.PAD_ATTRIB_NPTH else Point(p.GetPosition().x/1e6,p.GetPosition().y/1e6).buffer(3.1)
        for l in LY:
            if p.IsOnLayer(l) or p.GetAttribute()==K.PAD_ATTRIB_NPTH:(own if p.GetNetname()==net else ob)[l].append(g)
        if p.GetAttribute()!=K.PAD_ATTRIB_SMD:allv.append(g)
for t in b.GetTracks():
    a,c=t.GetStart(),t.GetEnd()
    if t.Type()==K.PCB_VIA_T:
        g=Point(a.x/1e6,a.y/1e6).buffer(t.GetWidth()/2e6);allv.append(g);ls=LY
    else:g=LineString([(a.x/1e6,a.y/1e6),(c.x/1e6,c.y/1e6)]).buffer(t.GetWidth()/2e6);ls=[t.GetLayer()]
    for l in ls:(own if t.GetNetname()==net else ob)[l].append(g)
T={l:STRtree(ob[l]) for l in LY};TV=STRtree(allv);S=.1
cache={}
def free(l,i,j,r):
    k=(l,i,j,r)
    if k not in cache:
        p=Point(i*S,j*S);cache[k]=51<=i*S<=149 and 51<=j*S<=141 and len(T[LY[l]].query(p,'dwithin',r+CL))==0
    return cache[k]
def via(i,j):return all(free(l,i,j,VR) for l in range(3)) and len(TV.query(Point(i*S,j*S),'dwithin',VR+.2))==0
s=(0,round(x0/S),round(y0/S));e=(0,round(x1/S),round(y1/S))
D={s:0};Q=[(0,s)];P={}
while Q:
    f,u=heapq.heappop(Q)
    if u==e:break
    l,i,j=u;d=D[u]
    if f-math.hypot(i-e[1],j-e[2])>d+1e-6:continue
    N=[(l,i+a,j+c,math.hypot(a,c)) for a in(-1,0,1) for c in(-1,0,1) if a or c]+([(m,i,j,20) for m in range(3) if m!=l] if via(i,j) else [])
    for m,a,c,co in N:
        if not free(m,a,c,w/2) and not(abs(a-e[1])+abs(c-e[2])<4 and m==0) and not(abs(a-s[1])+abs(c-s[2])<4 and m==0):continue
        v=(m,a,c)
        if d+co<D.get(v,1e9):D[v]=d+co;P[v]=u;heapq.heappush(Q,(d+co+math.hypot(a-e[1],c-e[2]),v))
else:print('no path');sys.exit(1)
path=[e]
while path[-1]!=s:path.append(P[path[-1]])
path.reverse();n=b.FindNet(net);V=lambda q:K.VECTOR2I(round(q[1]*S*1e6),round(q[2]*S*1e6))
i=0;cnt=0
while i<len(path)-1:
    if path[i][0]!=path[i+1][0]:
        v=K.PCB_VIA(b);v.SetPosition(V(path[i]));v.SetWidth(600000);v.SetDrill(300000);v.SetNet(n);b.Add(v);i+=1;cnt+=1;continue
    j=i+1;d=(path[j][1]-path[i][1],path[j][2]-path[i][2])
    while j+1<len(path) and path[j+1][0]==path[i][0] and (path[j+1][1]-path[j][1],path[j+1][2]-path[j][2])==d:j+=1
    t=K.PCB_TRACK(b);t.SetStart(V(path[i]));t.SetEnd(V(path[j]));t.SetWidth(int(w*1e6));t.SetLayer(LY[path[i][0]]);t.SetNet(n);b.Add(t);i=j
print('cost',D[e],'vias',cnt)
K.ZONE_FILLER(b).Fill(b.Zones());K.SaveBoard(sys.argv[2],b)
