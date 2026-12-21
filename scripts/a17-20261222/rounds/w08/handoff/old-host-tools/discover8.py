"""One bounded check of Android's paired TLS mDNS advertisements on the previous Wi-Fi interface."""
from install8 import owner,rows,trusted,adb,identity,check,utc
from pathlib import Path
import socket,sys,ipaddress,threading,logging,re
sys.path.insert(0,str(Path(__file__).parent/'w08/dnsdep'))
from zeroconf import Zeroconf,ServiceBrowser,IPVersion,ServiceStateChange
logging.getLogger('zeroconf').setLevel(logging.CRITICAL)
def paired():
    owner()
    old=[s.rsplit(':',1) for s,st,t in rows() if st=='offline' and s.count(':')==1]
    if len(old)!=1:print('no unique previous TLS endpoint');return
    host,port=old[0]
    assert ipaddress.ip_address(host).is_private and 1024<int(port)<65536 and port!='5555'
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as s:
        s.connect((host,int(port)))
        iface=s.getsockname()[0]
    assert ipaddress.ip_address(iface).is_private
    typ='_adb-tls-connect._tcp.local.'
    match=set();seen=threading.Event()
    def handle(zeroconf, service_type, name, state_change):
        if state_change==ServiceStateChange.Removed:return
        key=name[:-(len(typ)+1)]
        if not key.startswith('adb-') or '-'not in key[4:]:return
        if trusted(key[4:].rsplit('-',1)[0]):match.add(name);seen.set()
    zc=Zeroconf(interfaces=[iface],ip_version=IPVersion.V4Only)
    try:
        browser=ServiceBrowser(zc,typ,handlers=[handle])
        seen.wait(7)
        print(utc(),'verified target mDNS ads',len(match))
        if len(match)!=1:return
        info=zc.get_service_info(typ,next(iter(match)),timeout=3000)
        assert info and 1024<int(info.port)<=65535 and info.port!=5555
        ips=info.parsed_addresses(IPVersion.V4Only)
        assert len(ips)==1 and ipaddress.ip_address(ips[0]).is_private
        ep=ips[0]+':'+str(info.port)
        print('same address',ips[0]==host,'same port',int(port)==info.port)
        if 'connected to' not in adb('connect',ep,timeout=10):return
        active=[t for s,st,t in rows() if s==ep and st=='device']
        if len(active)==1:
            k=identity(active[0])
            check(k[0]=='tb371fc'and trusted(k[1]) and k[-1]=='_a','unexpected endpoint')
            print('verified paired Android, boot completed',k[4]=='1')
    finally:zc.close()
if __name__=='__main__':paired()
