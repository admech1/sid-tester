import sys,re,json,math
sys.argv=['gen.py','/tmp/kout']
exec(open('gen.py').read().replace("os.path.join(os.path.dirname(os.path.abspath(__file__)),'pages.py')","'pages.py'"))
import lib as L
K=10/2.54
n_=[0]
def gid(): n_[0]+=1; return 'gge%d'%(1000+n_[0])
def q(v): return ('%.2f'%v).rstrip('0').rstrip('.') if abs(v)>1e-6 else '0'
def sx(t):
    out=[[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)',t):
        if m[2]=='(':out.append([])
        elif m[2]==')':
            a=out.pop();out[-1].append(a)
        else: out[-1].append(m[1] if m[1] is not None else m[3])
    return out[0][0]
g1=lambda e,k:next((c for c in e if isinstance(c,list) and c and c[0]==k),None)
TREE={k:sx(v) for k,v in SYM.items()}
def shapes(sym,unit,x,y,rot,mir,elec=True,remap=None,hide_nums=False,keep=None):
    """returns EasyEDA sub-shapes for symbol placed at grid x,y"""
    def T(a,b):
        px,py=a,b
        if mir=='x' and rot==0: py=-py
        t=math.radians(rot); u=px*math.cos(t)-py*math.sin(t); v=px*math.sin(t)+py*math.cos(t)
        if mir=='y':u=-u
        return x*10+u*K,y*10-v*K
    tr=TREE[sym]; o=[]
    pn=g1(tr,'pin_names'); hn=pn and 'hide' in pn; hnum=g1(tr,'pin_numbers') is not None or hide_nums
    for sub in tr:
        if not(isinstance(sub,list) and sub[0]=='symbol'):continue
        u=int(sub[1].rsplit('_',2)[1]); st=int(sub[1].rsplit('_',2)[2])
        if u not in(0,unit) or st>1:continue
        for e in sub[2:]:
            k=e[0]
            fill=(g1(e,'fill') and g1(g1(e,'fill'),'type')[1]) or 'none'
            fc='#880000' if fill=='outline' else 'none'
            if k=='polyline':
                p=[T(float(c[1]),float(c[2])) for c in g1(e,'pts')[1:]]
                if fill=='outline': o.append('PG~'+' '.join(q(a)+' '+q(b) for a,b in p)+f'~#880000~1~0~{fc}~{gid()}~0')
                else:o.append('PL~'+' '.join(q(a)+' '+q(b) for a,b in p)+f'~#880000~1~0~none~{gid()}~0')
            elif k=='rectangle':
                a=T(*map(float,g1(e,'start')[1:3]));b=T(*map(float,g1(e,'end')[1:3]))
                if keep: 
                    mid=x*10
                    if keep=='L': a,b=(min(a[0],b[0]),a[1]),(mid-10,b[1])
                    else: a,b=(mid+10,a[1]),(max(a[0],b[0]),b[1])
                o.append(f'R~{q(min(a[0],b[0]))}~{q(min(a[1],b[1]))}~~~{q(abs(a[0]-b[0]))}~{q(abs(a[1]-b[1]))}~#880000~1~0~none~{gid()}~0~')
            elif k=='circle':
                c=T(*map(float,g1(e,'center')[1:3]));r=float(g1(e,'radius')[1])*K
                o.append(f'E~{q(c[0])}~{q(c[1])}~{q(r)}~{q(r)}~#880000~1~0~{fc}~{gid()}~0')
            elif k=='arc':
                a,m,b=[T(*map(float,g1(e,z)[1:3])) for z in('start','mid','end')]
                o.append('PL~'+' '.join(q(c)+' '+q(d) for c,d in(a,m,b))+f'~#880000~1~0~none~{gid()}~0')
            elif k=='pin':
                at=g1(e,'at');ln=float(g1(e,'length')[1]);an=math.radians(float(at[3]))
                px,py=float(at[1]),float(at[2])
                a=T(px,py);b=T(px+ln*math.cos(an),py+ln*math.sin(an))
                num=g1(e,'number')[1];nm=g1(e,'name')[1].replace('~{','').replace('}','').strip('~')
                if keep and (a[0]<x*10)!=(keep=='L'):continue
                if remap:num=remap.get(num,num)
                dx,dy=b[0]-a[0],b[1]-a[1]
                d=(180 if dx>0 else 0) if abs(dx)>abs(dy) else (90 if dy>0 else 270)
                if dx==dy==0:d=0
                path=f'M {q(a[0])} {q(a[1])} '+(f'h {q(dx)}' if abs(dx)>abs(dy) else f'v {q(dy)}')
                sn='0' if hn or nm=='' else '1'; su='0' if hnum else '1'
                # name inside body, number above the pin
                if abs(dx)>abs(dy):
                    s=1 if dx>0 else -1
                    N=(b[0]+4*s,b[1]+3,0,'start' if s>0 else 'end');M=((a[0]+b[0])/2,b[1]-1.5,0,'middle')
                else:
                    s=1 if dy>0 else -1
                    N=(b[0],b[1]+(11 if s>0 else -4),0,'middle');M=(b[0]+2,(a[1]+b[1])/2+3,0,'start')
                o.append(f'P~show~0~{num}~{q(a[0])}~{q(a[1])}~{d}~{gid()}~0^^{q(a[0])}~{q(a[1])}^^{path}~#880000^^{sn}~{q(N[0])}~{q(N[1])}~0~{nm or num}~{N[3]}~~~#0000FF^^{su}~{q(M[0])}~{q(M[1])}~0~{num}~{M[3]}~~~#0000FF^^0~{q(b[0])}~{q(b[1])}^^0~M {q(b[0])} {q(b[1])}')
    return o
def txt(kind,x,y,s,size='7pt',anchor='start',color='#000080',vis=1,bold=''):
    return f'T~{kind}~{q(x)}~{q(y)}~0~{color}~Arial~{size}~{bold}~~~comment~{s}~{vis}~{anchor}~{gid()}~0~'
def libn(ref,val,x,y,subs,rp,vp,dnp=False,uu=None,label=None):
    lc,pk,mk,mpn,u=L.P[val]; pu=L.FT[pk][0]; hand=val in L.HANDP
    at={'package':pk}
    if lc: at.update({'Supplier':'LCSC','Supplier Part':lc})
    at.update({'Manufacturer':mk,'Manufacturer Part':mpn,'JLCPCB Part Class':('Extended Part' if lc else 'Hand fitted') if hand else 'Basic Part','pre':ref,'name':label or val,'nameAlias':'Value','Value':val,'Add into BOM':'no' if hand or dnp else 'yes','Convert to PCB':'yes','spicePre':ref[0]})
    a='`'.join(f'{k}`{v}' for k,v in at.items())
    an=lambda j:{'left':'start','right':'end',None:'middle'}[j]
    t=[txt('P',rp[0]*K,rp[1]*K+(1 if abs(vp[1]-rp[1])<2 else 3),ref,anchor=an(rp[2])),txt('N',vp[0]*K,vp[1]*K+3,label or val,anchor=an(vp[2]))]
    return f'LIB~{q(x*10)}~{q(y*10)}~{a}~~0~{gid()}~{pu}~{u}~0~~yes~yes#@$'+'#@$'.join(subs+t)
def port(name,x,y,d):
    X,Y=x*10,y*10; w=max(sum(3 if c in 'IL1_' else 5.4 for c in name)+5,14)
    if d in'lr':
        s=1 if d=='r' else -1
        pts=[(X,Y),(X+5*s,Y-5),(X+(5+w)*s,Y-5),(X+(5+w)*s,Y+5),(X+5*s,Y+5),(X,Y)]
        T=(X+7*s,Y+3,0,'start' if s>0 else 'end')
        rot=0 if s<0 else 180
    else:
        s=-1 if d=='u' else 1
        pts=[(X,Y),(X-5,Y+5*s),(X-5,Y+(5+w)*s),(X+5,Y+(5+w)*s),(X+5,Y+5*s),(X,Y)]
        T=(X+3,Y+7*s,270,'start' if s<0 else 'end'); rot=90 if s<0 else 270
    return f'F~part_netLabel_netPort~{q(X)}~{q(Y)}~{rot}~{gid()}~~0^^{q(X)}~{q(Y)}^^{name}~#0000FF~{q(T[0])}~{q(T[1])}~{T[2]}~{T[3]}~1~Arial~6.5pt~{gid()}^^PL~'+' '.join(q(a)+' '+q(b) for a,b in pts)+f'~#0000FF~1~0~transparent~{gid()}~0'
def flag(name,x,y):
    X,Y=x*10,y*10
    if name=='GND':
        pl=[[(X,Y),(X,Y+10)],[(X-9,Y+10),(X+9,Y+10)],[(X-6,Y+12),(X+6,Y+12)],[(X-3,Y+14),(X+3,Y+14)],[(X-1,Y+16),(X+1,Y+16)]]
        return f'F~part_netLabel_gnD~{q(X)}~{q(Y)}~0~{gid()}~~0^^{q(X)}~{q(Y)}^^GND~#000000~{q(X)}~{q(Y+25)}~0~middle~0~Arial~7pt~{gid()}^^'+'^^'.join('PL~'+' '.join(q(a)+' '+q(b) for a,b in p)+f'~#000000~1~0~none~{gid()}~0' for p in pl)
    d=1 if RAIL[name][1] else -1
    pl=[[(X,Y),(X,Y+10*d)],[(X-6,Y+10*d),(X+6,Y+10*d)]]
    return f'F~part_netLabel_VCC~{q(X)}~{q(Y)}~0~{gid()}~~0^^{q(X)}~{q(Y)}^^{name}~#CC0000~{q(X)}~{q(Y+(20 if d>0 else -13))}~0~middle~1~Arial~7pt~{gid()}^^'+'^^'.join('PL~'+' '.join(q(a)+' '+q(b) for a,b in p)+f'~#CC0000~1~0~none~{gid()}~0' for p in pl)
# --- names for nets that have no label: from the KiCad netlist
import subprocess
kn={}
for ln in open('../gen/net.txt'):
    m=re.match(r'(Net-\S+) (.*)',ln)
    if m:
        for a in re.findall(r'(\S+?\.\d+)(?:\[[^\]]*\])?',m[2]): kn[a]=re.sub(r'Net-\((.*?)-(.*)\)',lambda z:'N_'+z[1]+'_'+re.sub(r'[~{}]','',z[2]).replace('Pad',''),m[1]).replace('/','_').replace('+','P').replace('-','M').replace("'",'S')
SW={'1':'2','2':'1'}
docs=[];unn=set()
for s in SH:
    o=[]
    W,Hh=1654,1169
    o.append(f'R~10~10~~~{W-20}~{Hh-20}~#808080~1~0~none~{gid()}~0~')
    o.append(txt('L',30,Hh-22,f'SID chip tester, 6581/8580. {s.title}. Sheet {s.page-1} of 4. Rev 0.2, 2026-12-22. All mounted parts JLCPCB Basic except J1, J2, J3, J4.','9pt'))
    op={}; labelled=set()
    segs=list(s.segs)
    on=lambda p,a:min(a[0][0],a[1][0])<=p[0]<=max(a[0][0],a[1][0]) and min(a[0][1],a[1][1])<=p[1]<=max(a[0][1],a[1][1])
    pinpos={}
    for r in s.rec:
        if r[0]=='c':
            _,sym,val,x,y,rot,mir,ref,unit,dnp,rp,vp,P=r
            if sym.startswith('PWR_'): o.append(flag(val,x,y));continue
            for n,p in P.items(): pinpos[f'{ref}.{n}']=p
            if sym=='WEACT_G4_SHORT':
                for side,nr,nv in(('L','J4',L.P2),('R','J3',L.P1)):
                    rm={str(i):str(i-24) for i in range(25,49)}
                    sub=shapes(sym,1,x,y,rot,mir,remap=rm if side=='R' else None,keep=side)
                    cx=(x-4.5)*G if side=='L' else (x+4.5)*G
                    o.append(libn(nr,nv,x-4.5 if side=='L' else x+4.5,y,sub,(cx,rp[1],None),(cx,rp[1]+2.2,None)))
                continue
            sub=shapes(sym,unit,x,y,rot,mir,remap=SW if val=='YELLOW' else None)
            if sym=='AMS1117':
                e=[z for z in sub if z.startswith('P~show~0~2~')][0]; z=e.replace('P~show~0~2~','P~show~0~4~',1).split('^^'); z[3]='0'+z[3][1:].replace('~VO~','~VO~'); z[4]='0'+z[4][1:].replace('~0~2~','~0~4~'); z=[re.sub(r'gge\d+',gid(),v) for v in z]; sub.append('^^'.join(z))
            if sym=='NE5532': op.setdefault(ref,[]).append((unit,x,y,sub,rp,vp,val));continue
            o.append(libn(ref,val,x,y,sub,rp,vp,dnp))
        elif r[0]=='l': o.append(port(r[1],r[2],r[3],r[4])) 
        elif r[0]=='nc':
            X,Y=r[1]*10,r[2]*10; o.append(f'O~{q(X)}~{q(Y)}~{gid()}~M {q(X-3)} {q(Y-3)} L {q(X+3)} {q(Y+3)} M {q(X+3)} {q(Y-3)} L {q(X-3)} {q(Y+3)}~#33cc33~0')
        elif r[0]=='t':
            sz=r[4]*K*0.75
            for i,l in enumerate(r[1].split('\\n')): o.append(txt('L',r[2]*10,r[3]*10+r[4]*K*(1.0+1.62*i),l,q(sz)+'pt',bold='bold' if r[5] else '',color='#333333'))
        elif r[0]=='fr': o.append(f'R~{q(r[1]*10)}~{q(r[2]*10)}~~~{q((r[3]-r[1])*10)}~{q((r[4]-r[2])*10)}~#A0A0A0~1~1~none~{gid()}~0~')
    for ref,us in op.items():
        us.sort(); a=us[0]; sub=[z for u in us for z in u[3]]
        extra=[txt('L',u[4][0]*K,u[4][1]*K+3,f'{ref} part B') if u[0]==2 else txt('L',u[1]*10-20,u[2]*10+3,f'{ref} supply',anchor='end') for u in us[1:]]
        o.append(libn(ref,a[6],a[1],a[2],sub,a[4],a[5])); o+=extra
    # wires, junctions
    js=set();ends=[e for g in segs for e in g]
    for p in set(ends)|set(s.pts):
        deg=sum((2 if(on(p,g) and p not in g) else 1 if p in g else 0) for g in segs)+s.pts.count(p)
        if deg>=3:js.add(p)
    for a,b in segs:
        cut=sorted([p for p in js if on(p,(a,b))]+[a,b])
        for u,v in zip(cut,cut[1:]):
            if u!=v:o.append(f'W~{q(u[0]*10)} {q(u[1]*10)} {q(v[0]*10)} {q(v[1]*10)}~#008800~1~0~none~{gid()}~0')
    for p in js:o.append(f'J~{q(p[0]*10)}~{q(p[1]*10)}~2.5~#CC0000~{gid()}~0')
    # name the unnamed nets with a small net label on a wire
    done=set()
    for pn,p in pinpos.items():
        nm=kn.get(pn)
        if not nm or nm in done:continue
        sg=[g for g in segs if on(p,g)]
        if not sg: unn.add((pn,nm)) ;continue
        done.add(nm); o.append(f'N~{q(p[0]*10)}~{q(p[1]*10)}~0~#0000FF~{nm}~{gid()}~start~{q(p[0]*10+2)}~{q(p[1]*10-2)}~Arial~5pt~0')
    for pn,nm in list(unn):
        if nm in done and pn in pinpos: unn.discard((pn,nm))
        elif pn in pinpos and nm not in done:
            p=pinpos[pn];done.add(nm);unn.discard((pn,nm)); o.append(f'N~{q(p[0]*10)}~{q(p[1]*10)}~0~#0000FF~{nm}~{gid()}~start~{q(p[0]*10+2)}~{q(p[1]*10-2)}~Arial~5pt~0')
    docs.append({'docType':'1','title':f'{s.page-1:02d} {s.name}','description':s.title,'dataStr':{'head':{'docType':'1','editorVersion':'6.5.51','newgId':True,'c_para':{'Prefix Start':'1'},'c_spiceCmd':'null','hasIdFlag':True,'x':'0','y':'0','importFlag':0,'transformList':''},'canvas':f'CA~{W}~{Hh}~#FFFFFF~yes~#CCCCCC~10~{W}~{Hh}~line~10~pixel~5~0~0','shape':o,'BBox':{'x':0,'y':0,'width':W,'height':Hh},'colors':{}}})
print('unnamed left',unn)
json.dump({'editorVersion':'6.5.51','docType':'5','title':'SID chip tester','description':'SID chip tester schematic rev 0.2. Footprints and part data: JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com).','colors':{},'schematics':docs},open('sch.json','w'),ensure_ascii=False,separators=(',',':'))
