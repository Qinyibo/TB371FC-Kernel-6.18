"""Check two exact on-device role changes from saved, filtered ROLE03B logs."""
import json, pathlib, re, hashlib
d=pathlib.Path(__file__).resolve().parent
def log(n):return (d/('live-'+n+'.log')).read_text(encoding='utf-8-sig')
def times(s,pat):
 return [float(t) for t in re.findall(r'(?mi)^\[\s*(\d+\.\d+)\] [^\n]*?'+pat,s)]
def events(s,p):return sorted(set(times(s,p)))
def check(v,what):
 if not v:raise RuntimeError(what)
def irq(s,driver):
 m=re.search(r'(?m)^252:((?:\s+\d+){8})\s+GICv3.*\b'+driver,s)
 check(m,'missing IRQ owner '+driver)
 return sum(map(int,m[1].split()))
def process(s):
 check('adbd=713 system_server=787 gadget=590' in s,'process change')
 check(re.search('gcc_usb3_prim_phy_pipe_clk +1 +1 +',s),'PIPE clock mismatch')
 check('smb1396_pps/parameters/enable N' in s and 'smb1396-cp/online 0' in s,'pump')
 check(not re.search('phy initialization timed.out|failed to enable ep0|data role mismatch|failed to enter mode|DR_SWAP .*failed|host role timed out|failed to initialize peripheral',s,re.I),'controller fault')
prev=log('before');process(prev)
result=[]
for n,orient,pdn in [(1,'reverse','pd1'),(2,'normal','pd2-on')]:
 p=log(pdn);o=log('off'+str(n));b=log('back'+str(n))
 for s in (p,o,b):process(s)
 for s in (p,b):check('orientation='+orient in s,'orientation')
 check('data_role=[host] device' in p and 'power_role=[sink]' in p and 'mode host' in p and 'host_connected=true' in p,'host role')
 check('1-1 class=09 speed=480' in p and '2-1 class=09 speed=10000' in p and 'port0-partner.1/active yes' in p,'actual hubs and DP')
 swap=events(p,'DR_SWAP_CHANGE_DR -> SNK_READY')[-1]
 deferred=events(p,'Deferring SOP discovery until USB host role')
 host=events(p,'new USB bus registered, assigned bus number 2')[-1]
 enter=events(p,'Rx VDM cmd 0xff01a144')[-1]
 cfg=events(p,'Rx VDM cmd 0xff01a151')[-1]
 ss=events(p,'new SuperSpeed Plus Gen 2x1 USB device')[-1]
 stop=events(o,'VBUS off')[-1]
 exit1=events(o,'USB bus 1 deregistered')[-1]
 exit2=events(o,'USB bus 2 deregistered')[-1]
 plugged=events(b,'VBUS on')[-1]
 ready=events(b,'BC1.2 data ready, type=1')[-1]
 check(swap<min(deferred)<=max(deferred)<host<enter<cfg<ss<stop<min(exit1,exit2)<=max(exit1,exit2)<plugged<ready,'order')
 check('partner=absent' in o and '/mode device' in o and 'not attached' in o,'detach')
 for pat in ('data_role=host [device]','state configured','g1/UDC a600000.usb','ep0in/transfer_type control','ep0out/transfer_type control','DEPCMD(0) = 0x00000006','DEVTEN = 0x00000257','DALEPENA = 0x0000000f','current_mode=ufp'):check(pat in b,pat)
 h=irq(p,'xhci');off=irq(o,'dwc3');ret=irq(b,'dwc3')
 check(irq(prev,'dwc3')<h<=off<ret,'IRQ transition')
 with (d/('stream-back'+str(n)+'.json')).open() as f:st=json.load(f)
 check(st['same_unit_boot_adbd'] and st['adbd']==713 and st['system_server']==787 and st['hashes_match'] and st['bytes_each']==16777216,'stream')
 check(ret<=st['irq'][0]<st['irq'][1]<st['irq'][2] and st['negotiation'][0]==orient,'stream IRQ')
 print('PASS',n,orient,'deferred',len(deferred),'host_ms',round((host-swap)*1000,2),'DP_config_ms',round((cfg-swap)*1000,2),'attached_seconds',round(stop-swap,2),'irq',h,off,ret,st['irq'][-1],'USB',st['negotiation'][-1])
 prev=b
print('PASS both orientations, native host hubs, IRQ handback, EP0 and bidirectional 16MiB. No claim on display output or SuperSpeed peripheral mode.')
