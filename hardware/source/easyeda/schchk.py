# independent: derive nets from the geometry in sch.json and compare with the KiCad netlist
import json,re,collections
d=json.load(open('sch.json'));par={}
def F(a):
    par.setdefault(a,a)
    while par[a]!=a:par[a]=par[par[a]];a=par[a]
    return a
def J(a,b):par[F(a)]=F(b)
pins={}
fl=lambda s:round(float(s),1)
refs=[];pk={}
for si,s in enumerate(d['schematics']):
    W=[];P=collections.defaultdict(list)
    for q in s['dataStr']['shape']:
        f=q.split('~')
        if f[0]=='W':
            n=[fl(v) for v in f[1].split()];W+=[((n[i],n[i+1]),(n[i+2],n[i+3])) for i in range(0,len(n)-2,2)]
        elif f[0]=='F':
            seg=q.split('^^');x,y=seg[1].split('~');P[(fl(x),fl(y))].append(('N',seg[2].split('~')[0]))
        elif f[0]=='N':P[(fl(f[1]),fl(f[2]))].append(('N',f[5]))
        elif f[0]=='LIB':
            a=f[3].split('`');a=dict(zip(a[::2],a[1::2]));refs.append(a['pre']);pk[a['pre']]=(a['package'],a.get('Supplier Part',''))
            for z in q.split('#@$')[1:]:
                g=z.split('~')
                if g[0]=='P':P[(fl(g[4]),fl(g[5]))].append(('P',a['pre']+'.'+g[3]))
    ND=set(P)|{e for w in W for e in w}
    for p in ND:
        for o in P[p]:J((si,p),o if o[0]=='N' else o)
        for a,b in W:
            if min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]) and (p in(a,b) or p in P): J((si,p),(si,a))
    for a,b in W:J((si,a),(si,b))
G=collections.defaultdict(lambda:[set(),set()])
for k in list(par):
    if k[0]=='P':G[F(k)][0].add(k[1])
    if k[0]=='N':G[F(k)][1].add(k[1])
E={}
for pn,nn in G.values():
    if len(nn)>1:print('SHORT',nn)
    if len(pn)>1 or nn: E[frozenset(pn)]=nn
K={}
for l in open('../gen/net.txt'):
    n,r=l.rstrip().split(' ',1); st=set()
    for a in re.findall(r'(\w+)\.(\d+)(?:\[[^\]]*\])?',r):
        ref,p=a
        if ref=='U1':ref,p=('J4',p) if int(p)<=24 else ('J3',str(int(p)-24))
        if ref=='D1':p={'1':'2','2':'1'}[p]
        st.add(ref+'.'+p)
    if 'U4.2' in st:st.add('U4.4')
    K[frozenset(st)]=n
print('parts',len(refs),'dups',[r for r,c in collections.Counter(refs).items() if c>1])
print('nets eda',len(E),'kicad',len(K),'same',len(set(E)&set(K)))
for a in set(K)-set(E):print('missing',K[a],sorted(a)[:8])
for a in set(E)-set(K):print('extra',E[a],sorted(a)[:8])
nl={}
for a,nn in E.items():nl[(list(nn) or ['?'])[0]]=sorted(a)
print('unnamed',[v for k,v in nl.items() if k=='?'])
bad=[(K[a],E[a]) for a in E if a in K and not K[a].startswith('Net-') and K[a].strip('/') not in E[a]];print('name diffs',bad)
json.dump({'nets':nl,'pk':pk},open('nets.json','w'),indent=0)
