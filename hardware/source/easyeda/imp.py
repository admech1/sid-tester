# fin.py routed-in.kicad_pcb ses out.kicad_pcb : import, add pours, fill
import pcbnew as K,sys,board as B
b=K.LoadBoard(sys.argv[1])
if sys.argv[2]!='-':
    import re
    t=open(sys.argv[2]).read();t=t[t.find('(network_out'):]
    LY={'Top':K.F_Cu,'GND_In1':K.In1_Cu,'Inner2':K.In2_Cu,'Bottom':K.B_Cu}
    c=lambda a,d:K.VECTOR2I(round(int(a)*100/1000)*1000,-round(int(d)*100/1000)*1000)
    old=set()
    for q in b.GetTracks():
        old.add((q.GetStart().x//2000,q.GetStart().y//2000) if q.Type()==K.PCB_VIA_T else frozenset([(q.GetStart().x//2000,q.GetStart().y//2000),(q.GetEnd().x//2000,q.GetEnd().y//2000)]))
    nn=0
    gv=[q.GetPosition() for q in b.GetTracks() if q.Type()==K.PCB_VIA_T];near=lambda u:any(abs(u.x-v.x)<9000 and abs(u.y-v.y)<9000 for v in gv)
    for m in re.finditer(r'\(net (?:"([^"]+)"|(\S+))\s*\n(.*?)(?=\n      \(net |\Z)',t,re.S):
        net=b.FindNet(m[1] or m[2]);assert net,m[1] or m[2]
        for w in re.finditer(r'\(path (\S+) (\d+)\s+([-\d\s]+)\)',m[3]):
            p=w[3].split();p=[c(p[i],p[i+1]) for i in range(0,len(p),2)]
            for u,v in zip(p,p[1:]):
                if u==v:continue
                if frozenset([(u.x//2000,u.y//2000),(v.x//2000,v.y//2000)]) in old:continue
                q=K.PCB_TRACK(b);q.SetStart(u);q.SetEnd(v);q.SetWidth(int(w[2])*100);q.SetLayer(LY[w[1]]);q.SetNet(net);b.Add(q);nn+=1
        for w in re.finditer(r'\(via "Via\[0-3\]_(\d+):(\d+)_um" (-?\d+) (-?\d+)',m[3]):
            u=c(w[3],w[4])
            if near(u):continue
            q=K.PCB_VIA(b);q.SetPosition(u);q.SetWidth(int(w[1])*1000);q.SetDrill(int(w[2])*1000);q.SetNet(net);b.Add(q);nn+=1
    print('added',nn)
K.SaveBoard(sys.argv[3],b);sys.exit()
have={z.GetZoneName() for z in b.Zones()}
for l,n in((K.F_Cu,'GNDT'),(K.B_Cu,'GNDB'),(K.In2_Cu,'GND2')):
    if n not in have:B.zone(b,g,l,n)
K.ZONE_FILLER(b).Fill(b.Zones());K.SaveBoard(sys.argv[3],b)
b.BuildConnectivity();print('unrouted',b.GetConnectivity().GetUnconnectedCount(False),'tracks',len(b.GetTracks()))
