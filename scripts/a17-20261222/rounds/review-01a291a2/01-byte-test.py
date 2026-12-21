"""One 64 KiB all-byte echo over the local, already authorized ADB server. No device files."""
import socket,struct,hashlib,sys,subprocess,time
def read(s,n):
    b=bytearray()
    while len(b)<n:
        block=s.recv(n-len(b))
        if not block:raise EOFError('short packet')
        b.extend(block)
    return bytes(b)
def request(s,msg):
    s.sendall(f'{len(msg):04x}'.encode()+msg)
    if read(s,4)!=b'OKAY':
        raise RuntimeError('local ADB rejected transport or shell')
def packet(s,kind,data):
    s.sendall(struct.pack('<BI',kind,len(data))+data)
def run(t):
    adb='E:/android-sdk/platform-tools/adb.exe'
    if not t.isdecimal():raise ValueError('expected transport ID')
    model=subprocess.check_output([adb,'-t',t,'shell','getprop','ro.product.device'],timeout=4)
    if model.strip().lower()!=b'tb371fc':raise RuntimeError('wrong model')
    src=bytes(range(256))*256
    start=time.monotonic()
    with socket.create_connection(('127.0.0.1',5037),timeout=6) as s:
        request(s,b'host:transport-id:'+t.encode())
        request(s,b'shell,v2,raw:cat')
        for i in range(0,len(src),4096):
            packet(s,0,src[i:i+4096])
        packet(s,4,b'')
        dst=bytearray()
        while time.monotonic()-start<10:
            kind,n=struct.unpack('<BI',read(s,5))
            if n>1048576:raise RuntimeError('unexpected size')
            data=read(s,n)
            if kind==1:
                dst.extend(data)
                if len(dst)>len(src):raise RuntimeError('excess bytes')
            elif kind==3:
                if data!=b'\x00':raise RuntimeError('command failed')
                break
            else:raise RuntimeError('unexpected stream or stderr')
        else:raise TimeoutError()
    if src!=dst:raise RuntimeError(f'mismatch: sent {len(src)} returned {len(dst)}')
    print('PASS transport',t,'bytes',len(dst),'distinct',len(set(dst)),'SHA256',hashlib.sha256(dst).hexdigest(),'cat exit 0')
if __name__=='__main__':run(sys.argv[1])
