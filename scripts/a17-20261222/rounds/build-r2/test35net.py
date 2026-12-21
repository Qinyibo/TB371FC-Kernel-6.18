"""Windows RNDIS path test. No routing or system setting changes."""
import os,ssl,socket,struct,secrets,ipaddress,concurrent.futures as ft
local=os.environ['UG_IPV4'];gateway=os.environ['UG_GW'];idx=int(os.environ['UG_IF'])
assert ipaddress.ip_address(local).is_private and ipaddress.ip_address(gateway).is_private
def con(kind):
 s=socket.socket(socket.AF_INET,kind)
 s.setsockopt(socket.IPPROTO_IP,31,struct.pack('!I',idx))
 s.settimeout(4)
 s.bind((local,0))
 return s
def lookup(host):
 token=secrets.token_bytes(2)
 packet=token+b'\x01\x00\x00\x01'+bytes(6)+b''.join(bytes([len(x)])+x.encode() for x in host.split('.'))+b'\0\x00\x01\x00\x01'
 with con(socket.SOCK_DGRAM) as s:
  s.connect((gateway,53));s.send(packet);data=s.recv(4096)
 assert token==data[:2] and data[2]&128 and (data[3]&15)==0
 off=len(packet)
 def skip(o):
  while data[o]:
   if data[o]&192==192:return o+2
   o+=1+data[o]
  return o+1
 for i in range(struct.unpack_from('!H',data,6)[0]):
  off=skip(off)
  typ,cl,ttl,n=struct.unpack_from('!HHIH',data,off);off+=10
  if typ==1 and n==4:
   addr=socket.inet_ntoa(data[off:off+4])
   if ipaddress.ip_address(addr).is_global:return addr
  off+=n
 raise ValueError('no public A record')
def test(h):
 stage='DNS'
 try:
  ip=lookup(h)
  stage='TCP'
  with con(socket.SOCK_STREAM) as s:
   s.connect((ip,443));assert s.getsockname()[0]==local
   stage='TLS'
   with ssl.create_default_context().wrap_socket(s,server_hostname=h) as a:
    stage='HTTP'
    a.sendall(('HEAD / HTTP/1.1\r\nHost: '+h+'\r\nConnection: close\r\n\r\n').encode())
    response=a.recv(1024).splitlines()[0].split()
    print(h,'bound DNS OK, HTTPS verified',response[1].decode(),a.version(),flush=True)
    return response[1].isdigit()
 except Exception as e:
  print(h,stage,type(e).__name__,getattr(e,'errno',None),flush=True)
  return False
with ft.ThreadPoolExecutor(3) as pool:results=list(pool.map(test,['www.baidu.com','www.microsoft.com','www.qq.com']))
if not any(results):raise SystemExit(2)
