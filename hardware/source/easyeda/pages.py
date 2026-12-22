# ================= MCU =================
m=Sheet('MCU','MCU board, control latches, expansion',2)
m.blurb='WeAct STM32G431 (or G474)\\nplug-in board, USB to the PC.\\nTwo 74HC595 latches for\\naddress and slow controls.'
# U1 module
P=m.c('WEACT_G4_SHORT','WeAct STM32G431/G474 SHORT',45,45)
net1={'PB11':'SID_RW','PB10':'SID_PHI2','PB2':'VCC_SNS_OUT','PB1':'VDD_SNS_OUT','PB0':'VDD_SNS_IN','PA7':'VCC_SNS_IN','PA6':'AUDIO_HI','PA5':'SID_CS','PA4':'DAC_OUT','PA3':'AUDIO_DC','PA2':'PUMP_P','PA1':'PUMP_N','PA0':'AUDIO_LO','VREF+':'VREF'}
net2={'PB12':'LATCH','PB13':'SCK','PB14':'LATCH_OE','PB15':'MOSI','PA8':'D0','PA9':'D1','PA10':'D2','PB3':'D3','PB4':'D4','PB6':'D5','PB7':'D6','PB9':'D7','PC6':'ADC_MCLK','PC10':'ADC_BCK','PA15':'ADC_LRCK','PB5':'ADC_DATA'}
for i,n in enumerate(H1):
    x,y=P[str(i+1)]
    if n in net1: m.l(net1[n],x,y,'l')
    elif n=='GND': m.w((x,y),(x-2,y)); m.gnd(x-2,y)
    elif n=='3V3': m.w((x,y),(x-4-2*i,y)); m.pw('+3V3',x-4-2*i,y)
    else: m.nc(x,y)
for i,n in enumerate(H2):
    x,y=P[str(i+25)]
    if n in net2: m.l(net2[n],x,y,'r')
    elif n=='GND': m.w((x,y),(x+2,y)); m.gnd(x+2,y)
    elif n=='5V': m.w((x,y),(x+5+3*i,y)); m.pw('+5V_USB',x+5+3*i,y)
    else: m.nc(x,y)
m.w((36,26),(30,26)); m.gnd(30,26); m.flag(32,26)
m.t('SHORT (square) WeAct board, two 2x12 headers, USB connector end first.\\nJ4 = header marked 3V3 GND B11... (WeAct P2), J3 = header marked VCC GND B13... (WeAct P1).\\nEach pair is one column: odd pin = lower line of the board label,\\neven pin = upper line (1/2 3V3, 3/4 GND, 5/6 B10/B11, 7/8 B2/V+).\\nThe G431 and G474 short boards have the same labels. VCC on the board = 5 V.\\nPA11/PA12 are USB. PC13 is the KEY button on the WeAct board (start test).\\nThe long 1x24 board and the F401 do not fit.',18,74)
m.t('Timers\\nSID_PHI2, SID_CS, SID_RW: TIM2 CH3, CH1, CH4, one timebase\\nPUMP_P, PUMP_N: TIM15 CH1/CH1N, 200 kHz with dead time\\nAUDIO_LO + AUDIO_HI: ADC1 + ADC2 sampled together\\nD0-D7 are on 5 V tolerant pins only',18,87)
# latches
m.frame(76,10,160,66,'Control and address latches (one 16-bit SPI transfer)')
u5=m.c('74HC595','74HC595D',98,26); u6=m.c('74HC595','74HC595D',98,50)
for u in(u5,u6):
    for n,nm in(('11','SCK'),('12','LATCH'),('13','LATCH_OE')): m.l(nm,*u[n],'l','input')
    x,y=u['10']; m.w((x,y),(x-7,y)); m.pw('+3V3',x-7,y)
    m.pw('+3V3',92,u['16'][1]-2); m.gnd(*u['8'])
    m.cap('100n',86,u['16'][1]+(-2 if u is u5 else -2)); m.w((86,u['16'][1]-2),(98,u['16'][1]-2),(98,u['16'][1]))
m.l('MOSI',*u5['14'],'l','input')
x,y=u5['9']; a,b=u6['14']; m.w((x,y),(x+2,y),(x+2,36.5),(82,36.5),(82,b),(a,b))
for q,n in zip(['15','1','2','3','4','5'],['VDD_OFF','SEL_12V','VCC_EN','CAP_6581','LOAD_1K','SID_RES']): m.l(n,*u5[q],'r','output')
x,y=u5['6']; m.w((x,y),(107.5,y)); R1=m.rh('1k',109,y); m.w((110.5,y),(112.5,y)); m.c('LED','YELLOW',114,y,180); m.w((115.5,y),(118,y)); m.gnd(118,y)
m.nc(*u5['7'])
for q,n in zip(['15','1','2','3','4'],['A0','A1','A2','A3','A4']): m.l(n,*u6[q],'r','output')
for q in['5','6','7','9']: m.nc(*u6[q])
m.t('Safe state at power-up: latch outputs are off and\\nthese resistors hold everything off, 9 V selected,\\n22 nF filter caps connected, SID in reset.',124,16)
for i,(n,up) in enumerate([('LATCH_OE',1),('VDD_OFF',1),('SEL_12V',0),('VCC_EN',0),('CAP_6581',0),('LOAD_1K',0),('SID_RES',0)]):
    y=26+3.5*i; m.l(n,136,y,'l','input'); m.rh('10k',137.5,y); m.w((139,y),(142,y))
    m.pw('+3V3' if up else 'GND',142,y)
# expansion
m.frame(76,69,160,95,'Expansion header: optional PCM1808 24-bit ADC module (not fitted)')
j=m.c('HDR8','Optional PCM1808 / expansion',112,83,dnp=True)
x,y=j['1']; m.w((x,y),(x-10,y)); m.pw('+3V3',x-10,y)
x,y=j['2']; m.w((x,y),(x-6,y)); m.gnd(x-6,y)
x,y=j['3']; m.w((x,y),(x-14,y)); m.pw('+5VA',x-14,y)
for n,k in zip('45678',['AUD_BUF','ADC_MCLK','ADC_BCK','ADC_LRCK','ADC_DATA']): m.l(k,*j[n],'l')
m.t('Only needed if the G431 internal ADC proves too noisy.\\nBCK and MCLK use PC10 and PC6.\\nI2S3 on the STM32.',122,78)
# ================= POWER =================
p=Sheet('Power','Power: everything from USB 5 V',3)
p.blurb='USB 5 V only, no plugpack.\\nCharge pump to about 16.5 V,\\nregulated 5 V for the SID,\\nswitched 9 V or 12 V,\\nSID supply current sensing.'
p.frame(4,6,118,33,'Charge pump: 5 V in, about 8.5 V (VP1), 16.5 V (VPUMP) and -4 V out')
p.pw('+5V_USB',6,14); p.w((6,14),(10.5,14)); p.c('FB','100R@100MHz',12,14,90); p.w((13.5,14),(44.5,14))
p.cap('22u 25V',17,14); p.cap('22u 25V',22,14)
p.l('PUMP_P',23,20,'l','input'); p.ch('100n',24.5,20); p.w((26,20),(35,20))
p.w((28,14),(28,15.5)); p.res('10k',28,15.5); p.w((28,18.5),(28,20))
p.w((32,14),(32,15.5)); p.c('D','1N4148WS',32,17,270); p.w((32,18.5),(32,20))
q1=p.c('PMOS','AO3401A',37,20,0,'x'); p.w(q1['2'],(38,14)); q2=p.c('NMOS','AO3400A',37,27); p.w(q1['3'],q2['3']); p.gnd(*q2['2'])
p.l('PUMP_N',28,27,'l','input'); p.w((28,27),(35,27)); p.res('10k',32,27,True)
p.w((38,23),(90,23))
def ds(x): p.c('DS','B5819W',x,14,180)
ds(46); p.w((47.5,14),(52.5,14)); p.w((50,14),(50,17)); p.c('C','22u 25V',50,18.5); p.w((50,20),(50,23))
ds(54); p.w((55.5,14),(65.5,14)); p.cap('22u 25V',59,14); p.pw('VP1',61,14); p.flag(63,14)
ds(67); p.w((68.5,14),(73.5,14)); p.w((71,14),(71,17)); p.c('C','10u 50V',71,18.5); p.w((71,20),(71,23))
ds(75); p.w((76.5,14),(84.5,14)); p.cap('10u 50V',80,14)
ds(86); p.w((87.5,14),(92.5,14)); p.w((90,14),(90,17)); p.c('C','10u 50V',90,18.5); p.w((90,20),(90,23))
ds(94); p.w((95.5,14),(108,14)); p.cap('10u 50V',99,14); p.cap('100n',105,14); p.pw('VPUMP',102,14); p.flag(108,14)
p.w((45,23),(45,24)); p.c('C','10u 25V',45,25.5); p.w((45,27),(52.5,27)); p.c('DS','B5819W',49,28.5,90); p.gnd(49,30)
p.c('DS','B5819W',54,27,0); p.w((55.5,27),(63,27)); p.cap('10u 25V',59,27); p.rh('10R',64.5,27); p.w((66,27),(79,27)); p.cap('10u 25V',70,27); p.w((79,27),(79,28)); p.pw('-4VA',79,28); p.flag(76,27)
p.t('Simulated at 90 mA + 30 mA SID load:\\nVPUMP 16.5 V, VP1 8.5 V, about 0.42 A from USB\\nplus about 50 mA for the WeAct board.',84,25.5)
# 5V
p.frame(4,35,64,51,'Regulated 5.0 V for the SID and analog, with current shunt')
p.pw('VP1',8,42); p.w((8,42),(11.5,42)); p.rh('10R',13,42); p.rh('10R',13,45); p.w((10,42),(10,45),(11.5,45)); p.w((14.5,45),(16,45),(16,42)); p.w((14.5,42),(26,42))
p.cap('10u 25V',21,42); p.l('VP1_S',18,42,'u'); p.flag(24,42); ua=p.c('AMS1117','AMS1117-5.0',30,42); p.gnd(*ua['1'])
p.w((34,42),(49.5,42)); p.cap('10u 16V tant',37,42,sym='CP'); p.cap('10u 16V tant',44,42,sym='CP'); p.pw('+5V_REG',41,42)
p.rh('10R',51,42); p.w((52.5,42),(61,42)); p.cap('10u 25V',55,42); p.pw('+5VA',58,42); p.flag(61,42)
# VCC switch
p.frame(66,35,118,55,'SID VCC switch (5 V)')
p.pw('+5V_REG',81,40); q=p.c('PMOS','AO3401A',80,43,0,'x'); p.w((81,40),(81,41)); p.w((70,40),(81,40)); p.cap('100n',70,40,False); p.res('100k',76,40); p.w((70,43),(78,43))
p.w((76,43),(76,43.5)); p.res('10k',76,43.5); q=p.c('NMOS','AO3400A',75,48.5); p.gnd(*q['2']); p.l('VCC_EN',72,48.5,'l','input'); p.w((72,48.5),(73,48.5))
p.w((81,45),(81,46),(107,46)); p.cap('10u 25V',87,46); p.cap('100n',92,46); p.res('4.7k',97,46,True); p.pw('SID_VCC',84,46); p.flag(107,46)
p.res('1k',103,46); p.c('LED','RED',103,50.5,90); p.gnd(103,52)
p.t('RED = SID powered,\\ndo not remove chip',106,49.5)
# VDD regulator
p.frame(4,57,70,90,'SID VDD: 8.98 V (default, 8580) or 11.93 V (6581), 65 mA limit')
p.pw('VPUMP',10,64); p.w((10,64),(24,64)); q3=p.c('NPN_BCE','D882',26,65,90); p.w((20,64),(20,65)); p.res('1.5k',20,65); p.w((20,68),(20,69),(26,69),(26,67))
p.w((28,64),(34.5,64)); p.l('VDD_E',30,64,'u'); p.rh('10R',36,64); p.w((37.5,64),(64,64))
q4=p.c('NPN_BEC','MMBT3904',33,68,270,'y'); p.w((33,66),(33,64)); p.w((26,69),(31,69)); p.w((35,69),(39,69),(39,64))
p.c('D','1N4148WS',33,73.5,0); p.w((31.5,73.5),(26,73.5)); p.w((34.5,73.5),(39,73.5),(39,69))
p.w((26,69),(26,79)); u=p.c('CJ431','CJ431',26,80,90,'y'); p.gnd(*u['3']); p.w((27,80),(54,80))
p.ch('100n',33,77); p.w((31.5,77),(26,77)); p.w((34.5,77),(36,77),(36,80))
p.w((48,64),(48,70)); p.res('3.9k',48,70); p.w((48,73),(48,80)); p.res('1.5k',48,80,True)
p.res('3.3k',54,80); q5=p.c('NMOS','AO3400A',53,85.5); p.w((54,83),(54,83.5)); p.gnd(*q5['2']); p.l('SEL_12V',49,85.5,'l','input'); p.w((49,85.5),(51,85.5))
p.w((20,69),(18,69),(18,72)); p.res('47R',18,72); q6=p.c('NMOS','AO3400A',17,78); p.w((18,75),(18,76)); p.gnd(*q6['2']); p.l('VDD_OFF',13,78,'l','input'); p.w((13,78),(15,78))
p.cap('10u 50V',57,64); p.cap('100n',63,64); p.pw('SID_VDD',60,64); p.flag(64,64)
p.t('Hardware default is 9 V, which is safe for both types.\\nFirmware identifies the chip at 9 V, then selects 12 V only for a 6581.',6,86.5)
# sense
p.frame(72,57,160,90,'Supply sensing (divide by 4), SID current = difference across the 10R shunts')
for i,(a,b,c) in enumerate([('VDD_E','VDD_SNS_IN',0),('SID_VDD','VDD_SNS_OUT',1),('VP1','VCC_SNS_IN',1),('VP1_S','VCC_SNS_OUT',0)]):
    x=78+20*i; y=67
    if c: p.pw(a,x,y)
    else: p.l(a,x,y,'u')
    p.res('30k',x,y); p.w((x,y+3),(x,y+5)); p.w((x,y+4),(x+7,y+4)); p.w((x+5,y+4),(x+5,y+5)); p.res('10k',x,y+5,True); p.cap('100n',x+5,y+5); p.l(b,x+7,y+4,'r','output')
p.t('Zero both readings with the socket empty before each test, so resistor tolerance cancels.\\nVDD current: 10 mV per mA. VCC current: 5 mV per mA (two 10R in parallel), includes a constant op-amp and regulator share.',74,80)
# ================= SID =================
s=Sheet('SID','SID socket, filter capacitors, load',4)
s.blurb='28-pin ZIF socket.\\nAll logic at 3.3 V via 1k.\\n470 pF or 22 nF filter caps,\\nswitched by firmware.\\nSwitchable 1k audio load.'
j=s.c('SID_6581_8580','SID socket, 28-pin 0.6in ZIF',50,42)
s.pw('SID_VDD',*j['28']); s.pw('SID_VCC',*j['25']); s.gnd(*j['14'])
s.l('SID_PHI2',28.5,32,'l','input'); s.rh('100R',30,32); s.w((31.5,32),(41,32))
for pins,nets,yc in [(['5','7','8','13'],['SID_RES','SID_RW','SID_CS','A4'],35.5),(['9','10','11','12'],['A0','A1','A2','A3'],40.5),(['15','16','17','18'],['D0','D1','D2','D3'],45.5),(['19','20','21','22'],['D4','D5','D6','D7'],50.5)]:
    r=s.c('RPACK4','4x1k',30,yc)
    for i in range(4):
        s.l(nets[i],*r[str(i+1)],'l','bidirectional' if nets[i][0]=='D' else 'input'); a=r[str(8-i)]; b=j[pins[i]]; assert a[1]==b[1],(a,b); s.w(a,b)
for n,k in [('1','CAP1A'),('2','CAP1B'),('3','CAP2A'),('4','CAP2B'),('26','SID_EXTIN'),('27','SID_AUDIO'),('24','POTX'),('23','POTY')]: s.l(k,*j[n],'r')
s.t('Close to socket pins 28 and 25',12,10); 
s.w((12,16),(19,16)); s.pw('SID_VDD',12,16); s.cap('100n',15,16); s.cap('10u 25V',19,16)
s.w((26,16),(33,16)); s.pw('SID_VCC',26,16); s.cap('100n',29,16); s.cap('10u 25V',33,16)
def bank(y0,A,B):
    s.l(A,76,y0,'l'); s.w((76,y0),(119,y0))
    for x,v in((79,'330p C0G'),(85,'100p C0G'),(91,'33p C0G')): s.w((x,y0),(x,y0+7)); s.c('C',v,x,y0+8.5); s.w((x,y0+10),(x,y0+17))
    s.l(B,76,y0+17,'l'); s.w((76,y0+17),(145,y0+17),(145,y0+16))
    for i in range(10): s.c('C','2.2n',98+4.6*i if False else 97+5*i,y0+1.5)
    s.w((119,y0),(142,y0)); s.w((97,y0+3),(145,y0+3),(145,y0+5))
    a=s.c('NMOS','2N7002',144,y0+7); b=s.c('NMOS','2N7002',144,y0+14,0,'x'); s.w(a['2'],b['2']); s.w(a['1'],(139,y0+7),(139,y0+14),b['1']); s.l('GATE_22N',139,y0+10,'l','input')
s.frame(68,6,160,28,'Filter capacitor 1: 463 pF fixed (6581), 22 nF bank switched in (8580), all C0G'); bank(10,'CAP1A','CAP1B')
s.frame(68,30,160,52,'Filter capacitor 2: same as 1'); bank(34,'CAP2A','CAP2B')
s.frame(68,54,112,74,'Filter capacitor switch drive')
s.pw('VPUMP',86,60); s.res('100k',86,60); s.w((86,63),(86,65)); s.w((86,64),(104,64)); q=s.c('NMOS','2N7002',85,67); s.gnd(*q['2']); s.l('CAP_6581',80,67,'l','input'); s.w((80,67),(83,67))
s.res('470k',92,64,True); s.cap('100n',98,64); s.l('GATE_22N',104,64,'r','output')
s.t('Low = 22 nF connected\\nHigh = 463 pF + about 10 pF switch capacitance',89,69.5)
s.frame(4,60,66,80,'Switchable 1k audio load (as fitted in the C64)')
s.l('SID_AUDIO',30,64,'l','input'); s.w((30,64),(34,64),(34,65)); s.res('1k',34,65); q=s.c('NMOS','AO3400A',33,71); s.w((34,68),(34,69)); s.gnd(*q['2']); s.l('LOAD_1K',27,71,'l','input'); s.w((27,71),(31,71))
s.frame(68,76,112,94,'EXT IN coupling'); s.l('EXT_DRV',84,85,'l','input'); s.ch('1u 50V',85.5,85); s.l('SID_EXTIN',87,85,'r','output')
s.frame(4,82,66,100,'Paddle inputs: fixed RC gives a known reading (about 152 and 78)')
for x,v,n in((16,'100k','POTX'),(40,'51k','POTY')):
    s.pw('SID_VCC',x,87); s.res(v,x,87); s.w((x,90),(x,91)); s.cap('2.2n',x,91); s.w((x,90.5),(x+4,90.5)); s.l(n,x+4,90.5,'r')
# ================= ANALOG =================
a=Sheet('Analog','Audio measurement and test signal',5)
a.blurb='Two audio ranges and a DC\\nchannel into the STM32 ADCs.\\nDAC drives EXT IN for\\nfilter sweeps.'
a.frame(4,6,100,34,'Audio low-pass (45 kHz, 2nd order) and normal range: x0.75, 4.4 V p-p full scale')
a.l('SID_AUDIO',13,20,'l','input'); a.ch('10u 50V',14.5,20); a.w((16,20),(20,20)); a.rh('10k',21.5,20); a.w((23,20),(33.5,20)); a.w((27,20),(27,21)); a.res('30k',27,21); a.l('VMID',27,24,'d')
a.rh('7.5k',35,20); a.w((36.5,20),(47,20)); a.cap('330p C0G',41,20)
u=a.c('NE5532','NE5532DR',50,21,ref='U7'); a.w(u['2'],(47,26),(56,26),(56,21)); a.w(u['1'],(59.5,21))
a.w((30,20),(30,12),(39.5,12)); a.w((30,16),(39.5,16)); a.ch('330p C0G',41,12); a.ch('330p C0G',41,16); a.w((42.5,12),(56,12),(56,21)); a.w((42.5,16),(56,16))
def outp(x,y,lab):
    a.rh('470R',x+1.5,y); a.w((x+3,y),(x+20,y)); a.cap('2.2n',x+6,y); a.w((x+11,y),(x+11,y+6)); d=a.c('BAV99','BAV99',x+13,y+6); a.pw('+3V3',*d['2']); a.gnd(*d['1']); a.l(lab,x+20,y,'r','output')
a.l('AUD_BUF',58,21,'u','output'); outp(59.5,21,'AUDIO_LO')
a.frame(4,36,100,58,'High range: a further x4 for single voices, noise floor and leakage')
a.l('AUD_BUF',42,44,'l','input'); a.w((42,44),(47,44)); u=a.c('NE5532','NE5532DR',50,45,unit=2,ref='U7'); a.w(u['6'],(44,46),(44,51)); a.w((44,50),(48.5,50)); a.rh('30k',50,50); a.w((51.5,50),(56,50),(56,45)); a.w(u['7'],(59.5,45)); a.res('10k',44,51); a.l('VMID',44,54,'d')
outp(59.5,45,'AUDIO_HI')
a.frame(102,6,160,34,'DC level of the audio pin (divide by 4)')
a.l('SID_AUDIO',118,14,'u','input'); a.res('30k',118,14); a.w((118,17),(118,20)); a.w((118,18),(132,18)); a.res('10k',118,20,True); a.w((125,18),(125,20)); a.cap('2.2n',125,20); a.l('AUDIO_DC',132,18,'r','output')
a.frame(4,60,78,84,'Test signal to EXT IN')
a.l('DAC_OUT',15,70,'l','input'); a.rh('1k',16.5,70); a.w((18,70),(31,70)); a.cap('2.2n',24,70); u=a.c('NE5532','NE5532DR',34,71,unit=2,ref='U6'); a.w(u['6'],(31,76),(40,76),(40,71)); a.w(u['7'],(43.5,71)); a.rh('470R',45,71); a.l('EXT_DRV',46.5,71,'r','output')
a.t('Keep the drive to 0.6 V p-p or less for an 8580.\\nThe 6581 accepts up to 3 V p-p.',50,75)
a.frame(80,60,160,84,'1.65 V mid-point reference')
a.l('VREF',90,66,'u','input'); a.res('10k',90,66); a.w((90,69),(90,71)); a.w((90,70),(105,70)); a.res('10k',90,71,True); a.w((97,70),(97,71)); a.cap('10u 25V',97,71); u=a.c('NE5532','NE5532DR',108,71,ref='U6'); a.w(u['2'],(105,76),(114,76),(114,71)); a.w(u['1'],(122,71),(122,72)); a.l('VMID',122,72,'d');
a.frame(102,36,160,58,'Op-amp supplies, +5 V and -4 V')
for x,r in((112,'U7'),(136,'U6')):
    u=a.c('NE5532','NE5532DR',x,48,unit=3,ref=r); a.pw('+5VA',x-1,43); a.w((x-1,43),u['8']); a.w((x-1,44),(x+5,44)); a.cap('100n',x+5,44)
    a.w(u['4'],(x-1,53)); a.pw('-4VA',x-1,53); a.w((x-1,52),(x+11,52)); a.cap('100n',x+11,52)
a.t('Running the op-amps from +5 V and -4 V keeps their outputs near the\\nADC range even in overload. BAV99 clamps and 470R protect the ADC pins.',84,87)
SH=[m,p,s,a]
OVERVIEW='Signal path: SID audio pin, coupling capacitor, 45 kHz low-pass, two gain ranges, STM32 ADC1 + ADC2, USB to the PC.\\nPower: USB 5 V only. Charge pump, regulated SID VCC, SID VDD switched between 9 V and 12 V.\\n\\nTest order: 1) power off, insert chip  2) VCC on, VDD 9 V, read the chip type and supply currents\\n3) 8580: stay at 9 V with 22 nF. 6581: change to 463 pF, then 12 V  4) run tests  5) power off, red LED out, remove chip.\\n\\nDraft for review. Not built or bench tested. Assembly: JLCPCB Basic parts. Hand fitted: U1 headers, J1 expansion header, J2 SID socket.'
