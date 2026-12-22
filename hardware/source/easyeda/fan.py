import pcbnew as K,math,sys,json,board as B
def fan(b,extra=()):
    from shapely.geometry import Point,Polygon,LineString
    from shapely.strtree import STRtree
    pads=[]
    for fp in b.GetFootprints():
        for p in fp.Pads():
            ps=p.GetEffectivePolygon();o=ps.Outline(0);pts=[(o.CPoint(i).x/1e6,o.CPoint(i).y/1e6) for i in range(o.PointCount())]
            pads.append((p,Polygon(pts),p.GetNetname(),fp.GetReference()))
    obs=[(g,n,ref) for p,g,n,ref in pads];holes=[];miss=[]
    W=[]
    todo=[t for t in pads if t[2]=='GND' and t[0].GetAttribute()==K.PAD_ATTRIB_SMD]
    big=lambda r,p:3 if (r in('Q2','U4') or r in('C3','C7','C9','C11','C4')) else 1
    for p,g,n,ref in todo:
        c=g.centroid;k=0;cand=[]
        for d in [x*.05 for x in range(8,50)]:
            for a in range(0,360,15):
                q=Point(c.x+d*math.cos(math.radians(a)),c.y+d*math.sin(math.radians(a)))
                if g.distance(q)<.32 or g.distance(q)>1.1:continue
                diag=0 if a%90==0 else .25
                cand.append((g.distance(q)+diag,q.x,q.y))
        cand.sort()
        want=big(ref,p)
        for _,x,y in cand:
            v=Point(x,y).buffer(.3);t=LineString([(c.x,c.y),(x,y)]).buffer(.2)
            if not(50.8<x<149.2 and 50.8<y<141.2):continue
            ok=all((g2.distance(v)>=(.2 if n2!='GND' else .12)) and (n2=='GND' or g2.distance(t)>=.2) for g2,n2,r2 in obs if g2 is not g)
            ok=ok and all(math.hypot(x-hx,y-hy)>.72 for hx,hy in holes) and all(math.hypot(x-mx,y-my)>4 for mx,my in((54,54),(146,54),(54,138),(146,138)))
            if not ok:continue
            holes.append((x,y));obs.append((v,'GND',''));obs.append((t,'GND',''))
            tr=K.PCB_TRACK(b);tr.SetStart(K.VECTOR2I(int(c.x*1e6),int(c.y*1e6)));tr.SetEnd(K.VECTOR2I(int(x*1e6),int(y*1e6)));tr.SetWidth(400000);tr.SetLayer(K.F_Cu);tr.SetNet(p.GetNet());b.Add(tr)
            vi=K.PCB_VIA(b);vi.SetPosition(K.VECTOR2I(int(x*1e6),int(y*1e6)));vi.SetWidth(600000);vi.SetDrill(300000);vi.SetNet(p.GetNet());b.Add(vi)
            k+=1
            if k>=want:break
        if not k:miss.append((ref,p.GetNumber()))
    P={(r,p.GetNumber()):p for p,_,_,r in pads}
    for r in('J3','J4'):
        p,q=P[r,'1'],P[r,'2'];tr=K.PCB_TRACK(b);tr.SetStart(p.GetPosition());tr.SetEnd(q.GetPosition());tr.SetWidth(800000);tr.SetLayer(K.F_Cu);tr.SetNet(p.GetNet());b.Add(tr)
    print('gnd pads',len(todo),'vias',len(holes),'missed',miss)
if __name__=='__main__':
    b=B.build(sys.argv[1],'t.kicad_pcb');fan(b);K.SaveBoard(sys.argv[2],b)
