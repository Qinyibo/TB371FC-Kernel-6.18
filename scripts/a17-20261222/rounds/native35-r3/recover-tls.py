"""Reauthorize nothing. Use the exact, known and still advertised TLS endpoint only."""
from wifi08 import *
import ipaddress
record=P/'.field.json'
old=json.loads(record.read_text())
def rows():return [l.split() for l in run('devices','-l').splitlines() if 'transport_id:' in l]
a=[l for l in rows() if l[-1]=='transport_id:'+str(old['t']) and 'product:tb371fc' in l]
check(len(a)==1 and a[0][1]=='offline','do not disrupt active sessions')
ep=a[0][0]
addr,pr=ep.rsplit(':',1)
check(ipaddress.IPv4Address(addr).is_private and 1024<int(pr)<65536 and pr!='5555','known DHCP link only')
md=[l.split() for l in run('mdns','services').splitlines() if '_adb-tls-connect.' in l and l.split()[-1].startswith(addr+':')]
check(len(md)==1,'no single known TLS advertisement')
log('same port',md[0][-1]==ep)
ep=md[0][-1]
check(ep.rsplit(':',1)[1].isdecimal() and 1024<int(ep.rsplit(':',1)[1])<65536 and not ep.endswith(':5555'),'TLS only')
tag=json.loads((P/'.local-10A.json').read_text())
s=md[0][0]
check(s.startswith('adb-') and trusted(s[4:].rsplit('-',1)[0],tag),'not the previously paired unit')
log('Matching previously verified TLS advertisement')
try:r=run('connect',ep)
except Exception:
 log('connection not acknowledged');raise SystemExit(3)
if 'connected to' not in r:log('no successful connection');raise SystemExit(2)
candidate=[l[-1].split(':')[1] for l in rows() if l[0]==ep and l[1]=='device']
check(len(candidate)==1,'no active link')
w=candidate[0]
wifiid(w)
old['t']=w
record.write_text(json.dumps(old))
log('verified same boot, wireless transport',w)
snap(w)
