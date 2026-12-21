import socket, time, threading, sys
BUF = b'\x5a' * (1024 * 1024)
def handle(conn, addr):
    try:
        mode = conn.recv(4)
        t0 = time.monotonic()
        total = 0
        if mode == b'SEND':
            end = t0 + 5.0
            while time.monotonic() < end:
                conn.sendall(BUF)
                total += len(BUF)
        elif mode == b'RECV':
            end = t0 + 5.0
            while time.monotonic() < end:
                d = conn.recv(262144)
                if not d: break
                total += len(d)
        dt = time.monotonic() - t0
        mbps = total * 8 / dt / 1e6 if dt > 0 else 0
        print(f"{mode.decode()} {addr[0]}: {total/1e6:.1f} MB in {dt:.2f}s = {mbps:.1f} Mbps", flush=True)
    finally:
        conn.close()
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('0.0.0.0', 19999))
s.listen(4)
s.settimeout(12)
for _ in range(2):
    try:
        c, a = s.accept()
        handle(c, a)
    except Exception as e:
        print("SRV_ERR:", e, flush=True)
        break
s.close()
