import pcbnew as K,json,sys,math,lib as L
TAB=[(-12.73,-1.9),(-10.9,-3.74),(-0.7,-3.74),(1.0,-2.6),(1.76,-1.3),(8.44,-1.3),(8.44,1.3),(1.76,1.3),(1.0,2.6),(-0.7,3.74),(-10.9,3.74),(-12.73,1.9)]
W,H=100,92
OX,OY=50,50
mm=lambda v:K.FromMM(round(v,4)); V=lambda x,y:K.VECTOR2I(mm(x),mm(y))
def load(pl):
    o={}
    for l in open(pl):
        r,x,y,a=l.split();o[r]=(float(x),float(y),int(a))
    return o
POWN={'+3V3','+5V_USB','SID_VCC','SID_VDD','VP1','VPUMP','+5VA','-4VA','+5V_REG','VP1_S','VDD_E'}
def build(pl,out):
    d=json.load(open('nets.json'));P=load(pl)
    b=K.BOARD();b.SetCopperLayerCount(4)
    b.SetLayerName(K.F_Cu,'Top');b.SetLayerName(K.B_Cu,'Bottom');b.SetLayerName(K.In1_Cu,'GND_In1');b.SetLayerName(K.In2_Cu,'Inner2')
    b.SetLayerType(K.In1_Cu,K.LT_POWER)
    ds=b.GetDesignSettings();ds.m_TrackMinWidth=mm(.15);ds.m_ViasMinSize=mm(.5);ds.m_MinClearance=mm(.15);ds.m_CopperEdgeClearance=mm(.3);ds.m_HoleToHoleMin=mm(.25)
    ns=ds.m_NetSettings;dc=ns.m_DefaultNetClass;dc.SetClearance(mm(.18));dc.SetTrackWidth(mm(.2));dc.SetViaDiameter(mm(.6));dc.SetViaDrill(mm(.3))
    pw=K.NETCLASS('Power');pw.SetClearance(mm(.18));pw.SetTrackWidth(mm(.5));pw.SetViaDiameter(mm(.8));pw.SetViaDrill(mm(.4));ns.m_NetClasses['Power']=pw
    N={}
    for n in d['nets']:
        ni=K.NETINFO_ITEM(b,n);b.Add(ni);N[n]=ni
        if n in POWN or n in PUMP: ni.SetNetClass(pw);
    pn={p:n for n,v in d['nets'].items() for p in v}
    for r,(x,y,a) in P.items():
        pk=d['pk'][r][0];f=L.FT[pk];fp=K.FOOTPRINT(b);fp.SetReference(r);fp.SetFPID(K.LIB_ID('eda',pk.replace('/','_')));fp.SetAttributes(K.FP_SMD if f[3][0][0] not in('SQ','TH') else K.FP_THROUGH_HOLE)
        fp.Reference().SetVisible(False)
        for s,px,py,w,h,n in f[3]:
            q=K.PAD(fp);q.SetNumber(n)
            if s in('SQ','TH'):
                q.SetAttribute(K.PAD_ATTRIB_PTH);q.SetShape(K.PAD_SHAPE_RECT if s=='SQ' else K.PAD_SHAPE_CIRCLE);q.SetSize(V(w*.254,h*.254));q.SetDrillSize(V(1.1 if r in('J3','J4') else 1.0,1.1 if r in('J3','J4') else 1.0));q.SetLayerSet(q.PTHMask())
            else:
                q.SetAttribute(K.PAD_ATTRIB_SMD);q.SetLayerSet(q.SMDMask())
                if s=='TAB':
                    q.SetShape(K.PAD_SHAPE_CUSTOM);q.SetSize(V(1.5,1.5));q.SetAnchorPadShape(K.PAD_SHAPE_RECT);px,py=-5.34,0
                    vv=K.VECTOR_VECTOR2I();[vv.append(V((u+5.34)*.254,v*.254)) for u,v in TAB];q.AddPrimitivePoly(vv,0,True)
                else:
                    q.SetShape(K.PAD_SHAPE_OVAL if s=='O' else K.PAD_SHAPE_RECT);q.SetSize(V(w*.254,h*.254))
            q.SetPos0(V(px*.254,py*.254));q.SetPosition(V(px*.254,py*.254))
            nn=pn.get(r+'.'+n)
            if r=='U4' and n=='4':nn=pn['U4.2']
            if nn:q.SetNet(N[nn])
            fp.Add(q)
        # courtyard from pads and body
        bx=max([abs(p[1])+p[3]/2 for p in f[3]]+[f[1]/2/.254])*.254;by=max([abs(p[2])+p[4]/2 for p in f[3]]+[f[2]/2/.254])*.254
        if r=='J2':by=11;bx=26.5
        c=K.FP_SHAPE(fp);c.SetShape(K.SHAPE_T_RECT);c.SetStart0(V(-bx-.1,-by-.1));c.SetEnd0(V(bx+.1,by+.1));c.SetStart(V(-bx-.1,-by-.1));c.SetEnd(V(bx+.1,by+.1));c.SetLayer(K.F_CrtYd);c.SetWidth(mm(.05));fp.Add(c)
        fp.SetPosition(V(x+OX,y+OY));fp.SetOrientationDegrees(a);b.Add(fp)
    for x,y in((4,4),(96,4),(4,88),(96,88)):
        fp=K.FOOTPRINT(b);fp.SetReference('MH%d'%(1+(x>50)+2*(y>50)));fp.Reference().SetVisible(False);q=K.PAD(fp);q.SetAttribute(K.PAD_ATTRIB_NPTH);q.SetShape(K.PAD_SHAPE_CIRCLE);q.SetSize(V(3.2,3.2));q.SetDrillSize(V(3.2,3.2));q.SetLayerSet(q.UnplatedHoleMask());fp.Add(q);fp.SetPosition(V(x+OX,y+OY));b.Add(fp)
        z=K.ZONE(b);z.SetIsRuleArea(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False);ls=K.LSET.AllCuMask();z.SetLayerSet(ls)
        o=z.Outline();o.NewOutline();[o.Append(mm(x+OX+3.1*math.cos(t*math.pi/8)),mm(y+OY+3.1*math.sin(t*math.pi/8))) for t in range(16)];b.Add(z)
    r=1.5
    for a,c in(((r,0),(W-r,0)),((W,r),(W,H-r)),((W-r,H),(r,H)),((0,H-r),(0,r))):
        s=K.PCB_SHAPE(b);s.SetShape(K.SHAPE_T_SEGMENT);s.SetStart(V(a[0]+OX,a[1]+OY));s.SetEnd(V(c[0]+OX,c[1]+OY));s.SetLayer(K.Edge_Cuts);s.SetWidth(mm(.1));b.Add(s)
    for cx,cy,a0 in((r,r,180),(W-r,r,270),(W-r,H-r,0),(r,H-r,90)):
        s=K.PCB_SHAPE(b);s.SetShape(K.SHAPE_T_ARC);pt=lambda t:V(cx+OX+r*math.cos(math.radians(t)),cy+OY+r*math.sin(math.radians(t)));s.SetArcGeometry(pt(a0),pt(a0+45),pt(a0+90));s.SetLayer(K.Edge_Cuts);s.SetWidth(mm(.1));b.Add(s)
    zone(b,N['GND'],K.In1_Cu,'GND1')
    b.BuildListOfNets();b.BuildConnectivity()
    K.SaveBoard(out,b);return b
def zone(b,net,layer,name,clr=.2,m=.35):
    z=K.ZONE(b);z.SetLayer(layer);z.SetNet(net);z.SetZoneName(name);z.SetLocalClearance(mm(clr));z.SetMinThickness(mm(.2));z.SetThermalReliefGap(mm(.25));z.SetThermalReliefSpokeWidth(mm(.4));z.SetIslandRemovalMode(K.ISLAND_REMOVAL_MODE_ALWAYS)
    o=z.Outline();o.NewOutline();[o.Append(mm(x+OX),mm(y+OY)) for x,y in((m,m),(W-m,m),(W-m,H-m),(m,H-m))];b.Add(z);return z
PUMP={'N_Q1_D','N_D3_K','N_D5_K','N_D6_K','N_D7_K','N_D2_K','N_D10_K','N_D10_A'}
if __name__=='__main__':
    build(sys.argv[1],sys.argv[2])
