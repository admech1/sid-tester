import re,sys,board
s=open(sys.argv[1]).read()
i=s.find('(class kicad_default ""');j=s.find('(circuit',i)
n=s[i+len('(class kicad_default ""'):j].split()
P=board.POWN|board.PUMP|{'+3V3'}
cls=lambda nm,ns,w,v,c=180:f'(class {nm} "" '+' '.join(ns)+f'\n (circuit (use_via {v}))\n (rule (width {w}) (clearance {c}.1)))\n'
LOW={'+3V3','-4VA','+5VA','SID_VCC','SID_VDD','+5V_REG','VDD_E'}
sg=[x for x in n if x not in P and x!='GND'];pw=[x for x in n if x in P and x not in LOW];lo=[x for x in n if x in LOW]
e=s.find('(wiring');
s=s[:i]+cls('sig',sg,200,'Via[0-3]_600:300_um')+cls('Power',pw,500,'Via[0-3]_800:400_um')+cls('low',lo,300,'Via[0-3]_600:300_um')+cls('gnd',['GND'],400,'Via[0-3]_600:300_um')+')\n'+s[e:]
open(sys.argv[2],'w').write(s);print(len(sg),len(pw))
