import json,lib as L,math
d=json.load(open('nets.json'));nets=d['nets'];pk=d['pk']
W,H=100,92
FIX={'J3':(38.57,20.5,270),'J4':(61.43,20.5,270),'J2':(58.5,74,180)}
def pads(p):
    o=[]
    for s,x,y,w,h,n in L.FT[p][3]:
        if s=='TAB':x,y,w,h=-2.15,0,21.17,7.48
        if s!='TAB' and False:pass
        o.append((n,x*.254,y*.254,w*.254,h*.254))
    return o
refs=sorted(pk)
# regions x0,y0,x1,y1
POW=(2,9,34,84);DIG=(35.5,41,58,61);UND=(42.5,12,57.5,37);CAP=(57,43,98,61);ANA=(66,9,98,45);BOT=(40,86.3,90,91);EXP=(92,46,98,84)
def reg(r):
    k=r.rstrip('0123456789');n=int(r[len(k):])
    if r in('U2','U3','C1','C2','R2','R3','R4','R5','R6','R7','R8','R1','D1'):return UND if r not in('R1','D1') else (35.5,41,58,61)
    if r in('RN1','RN2','R33'):return DIG
    if r in('RN3','RN4'):return BOT
    if r in('C30','C31','C32','C33','R37','R38','C62','C63'):return BOT
    if k=='C' and 34<=n<=60 or r in('Q9','Q10','Q11','Q12','Q13','R34','R35'):return CAP
    if r in('R36','Q14'):return CAP
    if k=='C' and n>=61 or k=='R' and n>=39 or r in('U6','U7','D13','D14'):return ANA
    if r=='J1':return (90,20,99,70)
    if r in('D11','R18'):return (24,64,31.5,84)
    return POW
out=[f'{W} {H} {len(refs)}'];idx={r:i for i,r in enumerate(refs)}
for r in refs:
    p=pads(pk[r][0]);f=L.FT[pk[r][0]]
    bx=max([abs(x)+w/2 for _,x,y,w,h in p]+[f[1]/2]);by=max([abs(y)+h/2 for _,x,y,w,h in p]+[f[2]/2])
    fx=FIX.get(r);g=reg(r) if not fx else (0,0,W,H)
    out.append(f'{r} {bx:.3f} {by:.3f} {1 if fx else 0} '+(' '.join(map(str,fx)) if fx else '0 0 0')+' '+' '.join(map(str,g))+f' {len(p)} '+' '.join(f'{n} {x:.3f} {y:.3f}' for n,x,y,_,_ in p))
wt=lambda n:{'GND':0,'+3V3':.15,'+5V_USB':.3,'SID_VCC':.3,'SID_VDD':.35,'VP1':.6,'VPUMP':.5,'+5VA':.3,'-4VA':.3,'+5V_REG':.5,'GATE_22N':.4,'CAP1A':1.2,'CAP1B':1.2,'CAP2A':1.2,'CAP2B':1.2}.get(n,2.2 if n in('N_D3_K','N_D10_K','N_D5_K','N_D7_K','N_D3_A','N_D9_K') else 1)
N=[(wt(n),[a.split('.') for a in v]) for n,v in nets.items() if len(v)>1 and wt(n)>0]
def pr(a,b,w=2):N.append((w,[a.split('.'),b.split('.')]))
for a,b in [('C1.1','U2.16'),('C2.1','U3.16'),('C73.1','U7.8'),('C74.1','U7.4'),('C75.1','U6.8'),('C76.1','U6.4'),('C30.1','J2.28'),('C32.1','J2.25'),('C31.1','J2.28'),('C33.1','J2.25'),('C16.1','U4.3'),('C17.1','U4.2'),('C18.1','U4.2'),('C1.2','U2.8'),('C20.1','Q3.2'),('C5.2','Q1.1')]:pr(a,b,2 if a not in('C1.2',) else .3)
for a in('C68','C69','C70'):pr(a+'.1',{'C68':'J4.20','C69':'J4.14','C70':'J4.15'}[a],.6)
for a,b in[('C3','Q1.2'),('C4','Q1.2'),('C3','Q2.2')]:pr(a+('.1' if b=='Q1.2' else '.2'),b,1.5)
for a,b in[('C7.2','Q2.2'),('C9.2','Q2.2'),('C11.2','Q2.2'),('D9.1','Q2.2'),('C12.1','D8.1')]:pr(a,b,.7)
out.append(str(len(N)))
for w,v in N: out.append(f'{w} {len(v)} '+' '.join(f'{idx[r]} {p}' for r,p in v))
out.append(open('keep.txt').read());open('place.in','w').write('\n'.join(out)+'\n');print(len(refs),len(N))
