import json,re,sys
from PIL import Image,ImageDraw
d=json.load(open('pcb.json'));S=float(sys.argv[2]) if len(sys.argv)>2 else 4.6;lay=[int(x) for x in sys.argv[1].split(',')];im=Image.new('RGB',(int(394*S),int(363*S)),(18,60,40) if 3 in lay else 'black');D=ImageDraw.Draw(im)
C={1:(200,70,60),2:(70,100,220),21:(150,150,90),22:(60,170,90),3:(255,255,255)}
P=lambda s:[((float(a)-4000)*S,(float(b)-3000)*S) for a,b in re.findall(r'(-?\d+\.?\d*) (-?\d+\.?\d*)',s)]
def ln(p,w,c):
    w=max(1,int(w*S+.5));D.line(p,fill=c,width=w,joint='curve')
    for x,y in(p[0],p[-1]):D.ellipse([x-w/2,y-w/2,x+w/2,y+w/2],fill=c)
def dr(q,ph):
    f=q.split('~');k=f[0]
    if k=='COPPERAREA' and ph==0 and int(f[2]) in lay:
        for i in json.loads(f[10]):
            i=['M'+r for r in i[0].split('M')[1:]]
            D.polygon(P(i[0]),fill=tuple(int(v*.45) for v in C[int(f[2])]))
            for r in i[1:]:D.polygon(P(r),fill=(18,60,40) if 3 in lay else 'black')
    elif k=='TRACK' and ph==1 and (int(f[2]) in lay and int(f[2])!=3 or f[2]=='10'):ln(P(f[4]),float(f[1]),C.get(int(f[2]),(255,0,255)))
    elif k=='TRACK' and ph==3 and f[2]=='3' and 3 in lay:ln(P(f[4]),float(f[1]),C[3])
    elif k=='VIA' and ph==1 or k=='HOLE' and ph==1:
        x,y=(float(f[1])-4000)*S,(float(f[2])-3000)*S;r=float(f[3])*S/(2 if k=='VIA' else 1);D.ellipse([x-r,y-r,x+r,y+r],fill=(170,170,170) if k=='VIA' else (0,0,0))
    elif k=='PAD' and ph==2 and (f[6]=='11' or int(f[6]) in lay):
        x,y=(float(f[2])-4000)*S,(float(f[3])-3000)*S;c=(225,190,90)
        if f[10]:D.polygon(P(f[10]),fill=c)
        else:
            w,h=float(f[4])*S/2,float(f[5])*S/2
            if round(float(f[11]))%180==90:w,h=h,w
            D.ellipse([x-w,y-h,x+w,y+h],fill=c) if f[1]=='ELLIPSE' else D.rounded_rectangle([x-w,y-h,x+w,y+h],min(w,h),fill=c)
        r=float(f[9])*S
        if r:D.ellipse([x-r,y-r,x+r,y+r],fill='black')
    elif k=='TEXT' and ph==3 and 3 in lay:
        for m in f[11].split('M')[1:]:ln(P(m),float(f[4]),C[3])
    elif k=='SOLIDREGION' and ph==3 and 3 in lay:D.polygon(P(f[3]),fill=C[3])
    elif k=='CIRCLE' and ph==3 and 3 in lay:
        x,y=(float(f[1])-4000)*S,(float(f[2])-3000)*S;r=.7*S;D.ellipse([x-r,y-r,x+r,y+r],fill=C[3])
for ph in range(4):
    for q in d['shape']:
        for z in q.split('#@$'):dr(z,ph)
im.save(sys.argv[3])
