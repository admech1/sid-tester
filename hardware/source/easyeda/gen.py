import re,uuid,math,csv,os,sys
G=2.54
OUT=sys.argv[1]; PROJ='sid-tester'
LIBD='/usr/share/kicad/symbols/'
NS=uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8'); _n=[0]
def U(*a):
    _n[0]+=1; return str(uuid.uuid5(NS,'sidt-%d'%_n[0]))
f=lambda v:('%.4f'%v).rstrip('0').rstrip('.') if abs(v)>1e-9 else '0'
# ---------- symbol library ----------
SYM={}; PINS={}   # name-> text ; name-> {num:(x,y,unit)}
def blk(lib,n):
    t=open(LIBD+lib+'.kicad_sym').read(); i=t.find(f'(symbol "{n}"'); j=t.find('\n  (symbol "',i+5); return t[i:j if j>0 else t.rindex(')')].rstrip()
def imp(lib,n,new,renum=None):
    b=blk(lib,n); m=re.search(r'extends "([^"]+)"',b); src=n
    if m: src=m.group(1); b=blk(lib,src)
    b=b.replace(f'(symbol "{src}',f'(symbol "{new}')
    if renum: b=re.sub(r'\(number "(\d+)"',lambda m:'(number "%s"'%renum[m.group(1)],b)
    SYM[new]=b; P={}
    for um in re.finditer(r'\(symbol "'+re.escape(new)+r'_(\d+)_(\d+)"(.*?)(?=\n    \(symbol "|\Z)',b,re.S):
        for p in re.split(r'\(pin ',um.group(3))[1:]:
            x,y=re.search(r'\(at ([-\d.]+) ([-\d.]+)',p).groups()
            P[re.search(r'\(number "([^"]+)"',p).group(1)]=(float(x),float(y),int(um.group(1)))
    PINS[new]=P
EF='(effects (font (size 1.27 1.27)))'
def box(new,w,h,pins,ref='U',extra='',pinlen=1,rect=True,names=True,nums=True):
    """pins: (num,name,type,x,y) in G units, y up; side inferred"""
    P={};s=[]
    for num,nm,ty,x,y in pins:
        if abs(x)>=w/2 and x<0: a=0
        elif abs(x)>=w/2 and x>0: a=180
        elif y>0: a=270
        else: a=90
        s.append(f'      (pin {ty} line (at {f(x*G)} {f(y*G)} {a}) (length {f(pinlen*G)}) (name "{nm}" {EF}) (number "{num}" {EF}))'); P[num]=(x*G,y*G,1)
    r=f'      (rectangle (start {f(-w/2*G)} {f(h/2*G)}) (end {f(w/2*G)} {f(-h/2*G)}) (stroke (width 0.254) (type default)) (fill (type background)))' if rect else ''
    SYM[new]=f'''(symbol "{new}" {'' if nums else '(pin_numbers hide) '}(pin_names (offset 1.016){'' if names else ' hide'}) (in_bom yes) (on_board yes)
    (property "Reference" "{ref}" (at 0 {f(h/2*G+1.27)} 0) {EF})
    (property "Value" "{new}" (at 0 {f(-h/2*G-1.27)} 0) {EF})
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "{new}_0_1"
{r}{extra}
    )
    (symbol "{new}_1_1"
{chr(10).join(s)}
    )
  )'''
    PINS[new]=P
def rail(name,down=False,ty='power_in'):
    new='PWR_'+re.sub(r'\W',lambda m:{'+':'P','-':'N'}.get(m.group(),'_'),name); d=-1 if down else 1
    if name=='GND': g='(polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))'
    else: g=f'(polyline (pts (xy -0.762 {f(d*1.27)}) (xy 0 {f(d*2.54)}) (xy 0.762 {f(d*1.27)})) (stroke (width 0) (type default)) (fill (type none))) (polyline (pts (xy 0 0) (xy 0 {f(d*2.54)})) (stroke (width 0) (type default)) (fill (type none)))'
    SYM[new]=f'''(symbol "{new}" (power) (pin_names (offset 0)) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "{name}" (at 0 {f(d*3.556)} 0) {EF})
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "{new}_0_1" {g})
    (symbol "{new}_1_1" (pin {ty} line (at 0 0 {270 if down else 90}) (length 0) hide (name "{name}" {EF}) (number "1" {EF})))
  )'''
    PINS[new]={'1':(0,0,1)}; RAIL[name]=(new,down)
RAIL={}
for r in ['+3V3','+5V_USB','VP1','VPUMP','+5V_REG','+5VA','SID_VCC','SID_VDD']: rail(r)
rail('GND',True); rail('-4VA',True)
SYM['PWR_FLAG']=f'''(symbol "PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)
    (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1 1)) hide))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "PWR_FLAG_0_0" (pin power_out line (at 0 0 90) (length 0) (name "pwr" {EF}) (number "1" {EF})))
    (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none))))
  )'''; PINS['PWR_FLAG']={'1':(0,0,1)}
for a in [('Device','R','R'),('Device','C','C'),('Device','C_Polarized','CP'),('Device','FerriteBead','FB'),('Device','D_Schottky','DS'),('Device','D','D'),('Device','LED','LED'),('Device','Q_NMOS_GSD','NMOS'),('Device','Q_PMOS_GSD','PMOS'),('Device','Q_NPN_BCE','NPN_BCE'),('Device','Q_NPN_BEC','NPN_BEC'),('Amplifier_Operational','NE5532','NE5532')]: imp(*a)
imp('Reference_Voltage','TL431DBZ','CJ431',{'1':'2','2':'1','3':'3'})  # CJ431 SOT-23: 1=REF 2=K 3=A
tri='''(polyline (pts (xy -0.9 -2.2) (xy 0.9 -2.2) (xy 0 -0.9) (xy -0.9 -2.2)) (stroke (width 0.2) (type default)) (fill (type none)))
 (polyline (pts (xy -0.9 -0.9) (xy 0.9 -0.9)) (stroke (width 0.2) (type default)) (fill (type none)))
 (polyline (pts (xy -0.9 0.9) (xy 0.9 0.9) (xy 0 2.2) (xy -0.9 0.9)) (stroke (width 0.2) (type default)) (fill (type none)))
 (polyline (pts (xy -0.9 2.2) (xy 0.9 2.2)) (stroke (width 0.2) (type default)) (fill (type none)))
 (polyline (pts (xy 0 -2.54) (xy 0 2.54)) (stroke (width 0.15) (type default)) (fill (type none)))
 (polyline (pts (xy -2.54 0) (xy 0 0)) (stroke (width 0.15) (type default)) (fill (type none)))'''
box('BAV99',0.1,0.1,[('1','A1','passive',0,-2),('2','K2','passive',0,2),('3','COM','passive',-2,0)],'D',tri,1,False,False)
H1=['3V3','3V3','GND','GND','PB10','PB11','PB2','VREF+','PB0','PB1','PA7','PC4','PA5','PA6','PA3','PA4','PA1','PA2','NRST','PA0','PC14','PC15','VBAT','PC13']
H2=['5V','5V','GND','GND','PB12','PB13','PB14','PB15','PC6','PA8','PA9','PA10','PA11','PA12','PA15','PC10','PC11','PB3','PB4','PB5','PB6','PB7','PB8','PB9']
ps=[]
for i,n in enumerate(H1): ps.append((str(i+1),n,'power_out' if i==0 else 'power_in' if n=='GND' else 'passive' if n in('3V3','VREF+','VBAT','NRST') else 'bidirectional',-9,23-2*i))
for i,n in enumerate(H2): ps.append((str(i+25),n,'power_out' if i==0 else 'power_in' if n=='GND' else 'passive' if n=='5V' else 'bidirectional',9,23-2*i))
box('WEACT_G4_SHORT',16,49,ps,'U')
box('SID_6581_8580',16,26,[('6','PHI2','input',-9,10),('5','~{RES}','input',-9,8),('7','R/~{W}','input',-9,7),('8','~{CS}','input',-9,6),('13','A4','input',-9,5)]+
 [(str(9+i),f'A{i}','input',-9,3-i) for i in range(4)]+[(str(15+i),f'D{i}','bidirectional',-9,(-2-i) if i<4 else (-3-i)) for i in range(8)]+
 [('1','CAP1A','passive',9,10),('2','CAP1B','passive',9,9),('3','CAP2A','passive',9,7),('4','CAP2B','passive',9,6),('26','EXT_IN','input',9,3),('27','AUDIO_OUT','output',9,0),('24','POTX','passive',9,-4),('23','POTY','passive',9,-6),
  ('28','VDD','power_in',-2,14),('25','VCC','power_in',2,14),('14','GND','power_in',0,-14)],'J')
Q595=[('15','QA'),('1','QB'),('2','QC'),('3','QD'),('4','QE'),('5','QF'),('6','QG'),('7','QH'),('9','QH\'')]
box('74HC595',8,12,[('14','SER','input',-5,4),('11','SRCLK','input',-5,2),('12','RCLK','input',-5,0),('10','~{SRCLR}','input',-5,-2),('13','~{OE}','input',-5,-4)]+
 [(n,q,'tri_state' if n!='9' else 'output',5,4-i) for i,(n,q) in enumerate(Q595)]+[('16','VCC','power_in',0,7),('8','GND','power_in',0,-7)])
box('RPACK4',4,4,[(str(i+1),f'{i+1}','passive',-3,1.5-i) for i in range(4)]+[(str(8-i),f'{8-i}','passive',3,1.5-i) for i in range(4)],'RN',names=False)
box('AMS1117',6,4,[('3','VI','power_in',-4,0),('2','VO','power_out',4,0),('1','GND','power_in',0,-3)])
box('HDR8',4,17,[(str(i+1),n,'passive',-3,7-2*i) for i,n in enumerate(['3V3','GND','+5VA','AUDIO','MCLK','BCK','LRCK','DATA'])],'J')
# ---------- parts ----------
R=lambda c:(c,'Resistor_SMD:R_0603_1608Metric')
PART={'10R':R('C22859'),'47R':R('C23182'),'100R':R('C22775'),'470R':R('C23179'),'1k':R('C21190'),'1.5k':R('C22843'),'3.3k':R('C22978'),'3.9k':R('C23018'),'4.7k':R('C23162'),'7.5k':R('C23234'),'10k':R('C25804'),'30k':R('C22984'),'51k':R('C23196'),'100k':R('C25803'),'470k':R('C23178'),
'100n':('C14663','Capacitor_SMD:C_0603_1608Metric'),'2.2n':('C28260','Capacitor_SMD:C_0805_2012Metric'),'330p C0G':('C1664','Capacitor_SMD:C_0603_1608Metric'),'100p C0G':('C14858','Capacitor_SMD:C_0603_1608Metric'),'33p C0G':('C1663','Capacitor_SMD:C_0603_1608Metric'),
'1u 50V':('C28323','Capacitor_SMD:C_0805_2012Metric'),'10u 25V':('C15850','Capacitor_SMD:C_0805_2012Metric'),'10u 50V':('C13585','Capacitor_SMD:C_1206_3216Metric'),'22u 25V':('C12891','Capacitor_SMD:C_1206_3216Metric'),'10u 16V tant':('C7171','Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A'),
'100R@100MHz':('C1015','Inductor_SMD:L_0805_2012Metric'),'B5819W':('C8598','Diode_SMD:D_SOD-123'),'1N4148WS':('C2128','Diode_SMD:D_SOD-323'),'BAV99':('C2500','Package_TO_SOT_SMD:SOT-23'),'RED':('C84256','LED_SMD:LED_0805_2012Metric'),'YELLOW':('C2296','LED_SMD:LED_0805_2012Metric'),
'AO3400A':('C20917','Package_TO_SOT_SMD:SOT-23'),'AO3401A':('C15127','Package_TO_SOT_SMD:SOT-23'),'2N7002':('C8545','Package_TO_SOT_SMD:SOT-23'),'D882':('C9634','Package_TO_SOT_SMD:SOT-89-3'),'MMBT3904':('C20526','Package_TO_SOT_SMD:SOT-23'),'CJ431':('C3113','Package_TO_SOT_SMD:SOT-23'),
'AMS1117-5.0':('C6187','Package_TO_SOT_SMD:SOT-223-3_TabPin2'),'74HC595D':('C5947','Package_SO:SOIC-16_3.9x9.9mm_P1.27mm'),'NE5532DR':('C7426','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'),'4x1k':('C20197','Resistor_SMD:R_Array_Convex_4x0603')}
HAND={'WeAct STM32G431/G474 SHORT':'', 'SID socket, 28-pin 0.6in ZIF':'Package_DIP:DIP-28_W15.24mm_Socket','Optional PCM1808 / expansion':'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical'}
CNT={}; ALL=[]
def nref(p): CNT[p]=CNT.get(p,0)+1; return f'{p}{CNT[p]}'
ROOT=U()
class Sheet:
    def __init__(s,name,title,page): s.name=name;s.title=title;s.page=page;s.uuid=U();s.sid=U();s.items=[];s.segs=[];s.pts=[];s.used=set();s.rec=[]
    def c(s,sym,val,x,y,rot=0,mir=None,ref=None,unit=1,dnp=False,tx=None):
        pre={'R':'R','C':'C','CP':'C','FB':'FB','DS':'D','D':'D','LED':'D','BAV99':'D','NMOS':'Q','PMOS':'Q','NPN_BCE':'Q','NPN_BEC':'Q','RPACK4':'RN','HDR8':'J','SID_6581_8580':'J'}.get(sym,'U')
        ref=ref or nref(pre); s.used.add(sym); P={}
        for n,(px,py,u) in PINS[sym].items():
            if u not in(0,unit): continue
            if mir=='x' : py=-py if rot==0 else py
            t=math.radians(rot); a=px*math.cos(t)-py*math.sin(t); b=px*math.sin(t)+py*math.cos(t)
            if mir=='y': a=-a
            P[n]=(round(x+a/G,3),round(y-b/G,3))
        pw=sym.startswith('PWR_')
        s.pts+=P.values()
        X,Y=x*G,y*G
        if sym in('R','C','CP','FB','DS','D','LED'):
            vert=(rot in(0,180))==(sym in('R','C','CP','FB'))
            rp,vp=((X+2.3,Y-1.1,'left'),(X+2.3,Y+1.1,'left')) if vert else (((X,Y-5.4,None),(X,Y-3.5,None)) if sym in('C','FB') else ((X,Y-3.9,None),(X,Y-2.1,None)))
        elif sym in('NMOS','PMOS','NPN_BCE','NPN_BEC','CJ431','BAV99'):
            rp,vp=((X+4.6,Y-1.1,'left'),(X+4.6,Y+1.1,'left')) if rot==0 else ((X+3.3,Y-1.1,'left'),(X+3.3,Y+1.1,'left')) if sym=='CJ431' else ((X-1,Y+5.2,None),(X-1,Y+7.2,None)) if False else ((X+1.5,Y-5.6,'left'),(X+1.5,Y-3.7,'left')) if mir=='y' else ((X+4.2,Y+1.2,'left'),(X+4.2,Y+3.2,'left'))
        elif sym=='NE5532': rp,vp=(X+1.5,Y-5.2,'left'),(X+1.5,Y-3.4,'left')
        elif sym=='RPACK4': rp,vp=(X,Y-6.3,None),(X,Y+0,None)
        elif sym=='74HC595': rp,vp=(X+2,Y-16.6,'left'),(X+2,Y+17,'left')
        elif sym=='WEACT_G4_SHORT': rp,vp=(X,Y-64,None),(X,Y+64.5,None)
        elif sym=='SID_6581_8580': rp,vp=(X+8,Y-34.5,'left'),(X+4,Y+35,'left')
        elif sym=='AMS1117': rp,vp=(X,Y-8.2,None),(X,Y-6.3,None)
        elif sym=='HDR8': rp,vp=(X,Y-23.5,None),(X,Y+23.5,None)
        elif pw:
            nm=[k for k,v in RAIL.items() if v[0]==sym]; rp=(X,Y,None); vp=(X,Y+(4.0 if nm and RAIL[nm[0]][1] else -3.6),None)
        if sym!='PWR_FLAG': s.rec.append(('c',sym,val,x,y,rot,mir,ref,unit,dnp,rp,vp,dict(P)))
        lc,fp=PART.get(val,('',HAND.get(val,'')))
        # text in schematic is stored relative to the symbol angle
        ta=90 if rot in(90,270) else 0
        def eff(j,h): return '(effects (font (size 1.27 1.27))'+(f' (justify {j})' if j else '')+(' hide' if h else '')+')'
        jr=lambda j:( {'left':'right'}.get(j,j) if (rot==90)!=(mir=='y') else j)
        hidev= pw and sym=='PWR_GND' or sym=='PWR_FLAG'
        q=[f'  (symbol (lib_id "SIDT:{sym}") (at {f(X)} {f(Y)} {rot})'+(f' (mirror {mir})' if mir else '')+f' (unit {unit}) (in_bom {"no" if pw else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid {U()})',
         f'    (property "Reference" "{ref}" (at {f(rp[0])} {f(rp[1])} {ta}) {eff(jr(rp[2]),pw)})',
         f'    (property "Value" "{val}" (at {f(vp[0])} {f(vp[1])} {ta}) {eff(jr(vp[2]),hidev)})',
         f'    (property "Footprint" "{fp}" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) hide))',
         f'    (property "Datasheet" "" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) hide))']
        if lc: q.append(f'    (property "LCSC" "{lc}" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) hide))')
        for n in P: q.append(f'    (pin "{n}" (uuid {U()}))')
        q.append(f'    (instances (project "{PROJ}" (path "/{ROOT}/{s.uuid}" (reference "{ref}") (unit {unit}))))\n  )')
        s.items.append('\n'.join(q))
        if not pw and unit==1: ALL.append((ref,val,fp,lc,dnp))
        return P
    def pw(s,name,x,y): s.c(RAIL[name][0],name,x,y,ref='#PWR%03d'%int(nref('#')[1:]))
    def gnd(s,x,y): s.pw('GND',x,y)
    def flag(s,x,y): s.c('PWR_FLAG','PWR_FLAG',x,y,ref='#FLG%03d'%int(nref('$')[1:]))
    def w(s,*p):
        for a,b in zip(p,p[1:]):
            assert a[0]==b[0] or a[1]==b[1],(s.name,a,b)
            if a!=b: s.segs.append((a,b))
    def l(s,name,x,y,d='r',shape='bidirectional'):
        a={'r':0,'l':180,'u':90,'d':270}[d]; j='left' if d in'ru' else 'right'
        s.items.append(f'  (global_label "{name}" (shape {shape}) (at {f(x*G)} {f(y*G)} {a}) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify {j})) (uuid {U()}))'); s.pts.append((x,y)); s.rec.append(('l',name,x,y,d))
    def nc(s,x,y): s.rec.append(('nc',x,y)); s.items.append(f'  (no_connect (at {f(x*G)} {f(y*G)}) (uuid {U()}))')
    def t(s,txt,x,y,size=1.5,b=False): s.rec.append(('t',txt,x,y,size,b)); s.items.append(f'  (text "{txt}" (at {f(x*G)} {f(y*G)} 0) (effects (font (size {size} {size}){" bold" if b else ""}) (justify left top)) (uuid {U()}))')
    def frame(s,x0,y0,x1,y1,title):
        x0=max(x0,5.5)
        s.rec.append(('fr',x0,y0,x1,y1)); s.items.append(f'  (rectangle (start {f(x0*G)} {f(y0*G)}) (end {f(x1*G)} {f(y1*G)}) (stroke (width 0.2) (type dash) (color 120 120 120 1)) (fill (type none)) (uuid {U()}))'); s.t(title,x0+.6,y0+.6,2.0,True)
    # helpers
    def cap(s,val,x,y,g=True,sym='C'):   # top pin at (x,y)
        P=s.c(sym,val,x,y+1.5); 
        if g: s.gnd(x,y+3)
        return P
    def res(s,val,x,y,g=False):
        P=s.c('R',val,x,y+1.5)
        if g: s.gnd(x,y+3)
        return P
    def rh(s,val,x,y): return s.c('R',val,x,y,90)  # pins x-1.5 / x+1.5
    def ch(s,val,x,y): return s.c('C',val,x,y,90)
    def text(s):
        def on(p,a): (x0,y0),(x1,y1)=a; return min(x0,x1)<=p[0]<=max(x0,x1) and min(y0,y1)<=p[1]<=max(y0,y1)
        js=set(); ends=[e for g in s.segs for e in g]
        for p in set(ends)|set(s.pts):
            deg=sum((2 if (on(p,g) and p not in g) else 1 if p in g else 0) for g in s.segs)+s.pts.count(p)
            if deg>=3: js.add(p)
        o=[f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {s.uuid})\n  (paper "A3")',f'  (title_block (title "{s.title}") (date "2026-12-22") (rev "0.2") (company "SID chip tester") (comment 1 "All mounted parts are JLCPCB Basic parts except plug-in hardware (U1, J1, J2)"))','  (lib_symbols']
        for k in sorted(s.used): o.append('    '+SYM[k].replace(f'(symbol "{k}"',f'(symbol "SIDT:{k}"',1))
        o.append('  )')
        for p in js: o.append(f'  (junction (at {f(p[0]*G)} {f(p[1]*G)}) (diameter 0) (color 0 0 0 0) (uuid {U()}))')
        S2=[]
        for a,b in s.segs:
            cut=sorted([p for p in js if on(p,(a,b))]+[a,b]); S2+=[(u,v) for u,v in zip(cut,cut[1:]) if u!=v]
        for a,b in S2: o.append(f'  (wire (pts (xy {f(a[0]*G)} {f(a[1]*G)}) (xy {f(b[0]*G)} {f(b[1]*G)})) (stroke (width 0) (type default)) (uuid {U()}))')
        return '\n'.join(o+s.items)+'\n)\n'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'pages.py')).read())
# ---------- write ----------
os.makedirs(OUT,exist_ok=True)
for s in SH: open(f'{OUT}/{s.name}.kicad_sch','w').write(s.text())
r=[f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {ROOT})\n  (paper "A4")\n  (title_block (title "SID chip tester: overview") (date "2026-12-22") (rev "0.2") (company "SID chip tester"))\n  (lib_symbols)']
def rt(t,x,y,z=1.5,b=''): r.append(f'  (text "{t}" (at {x} {y} 0) (effects (font (size {z} {z}){b}) (justify left top)) (uuid {U()}))')
rt('SID chip tester, 6581 and 8580',20,18,3.5,' bold')
rt(OVERVIEW,20,95,1.7)
for i,s in enumerate(SH):
    x=20+64*i
    r.append(f'''  (sheet (at {x} 40) (size 54 34) (fields_autoplaced) (stroke (width 0.15) (type solid)) (fill (color 0 0 0 0.0)) (uuid {s.uuid})
    (property "Sheetname" "{s.name}" (at {x} 39 0) (effects (font (size 1.8 1.8)) (justify left bottom)))
    (property "Sheetfile" "{s.name}.kicad_sch" (at {x} 75 0) (effects (font (size 1.27 1.27)) (justify left top)))
    (instances (project "{PROJ}" (path "/{ROOT}" (page "{s.page}")))))''')
    rt(s.blurb,x+2,43,1.4)
r.append('  (sheet_instances (path "/" (page "1")))\n)')
open(f'{OUT}/{PROJ}.kicad_sch','w').write('\n'.join(r)+'\n')
open(f'{OUT}/SIDT.kicad_sym','w').write('(kicad_symbol_lib (version 20220914) (generator kicad_symbol_editor)\n  '+'\n  '.join(SYM[k] for k in sorted(SYM))+'\n)\n')
open(f'{OUT}/sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "SIDT")(type "KiCad")(uri "${KIPRJMOD}/SIDT.kicad_sym")(options "")(descr "SID tester symbols"))\n)\n')
open(f'{OUT}/{PROJ}.kicad_pro','w').write('{\n  "meta": {"filename": "%s.kicad_pro", "version": 1},\n  "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},\n  "sheets": [],\n  "text_variables": {}\n}\n'%PROJ)
g={}
for ref,val,fp,lc,dnp in ALL: g.setdefault((val,fp,lc,dnp),[]).append(ref)
with open(f'{OUT}/{PROJ}-bom-jlc.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['Comment','Designator','Footprint','LCSC Part #','Qty'])
    for (v,fp,lc,d),rs in sorted(g.items(),key=lambda k:k[1][0]):
        if lc: w.writerow([v,','.join(rs),fp.split(':')[-1],lc,len(rs)])
print(len(ALL),'parts',len([1 for k in g if k[2]]),'JLC lines')
