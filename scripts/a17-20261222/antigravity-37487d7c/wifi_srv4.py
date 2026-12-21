import socket, time, threading
BUF = b'\x5a' * (512 * 1024)
def handle(conn, addr, results, lock):
    try:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        mode = conn.recv(4)
        t0 = time.monotonic()
        total = 0
        end = t0 + 4.0
        if mode == b'SEND':
            while time.monotonic() < end:
                conn.sendall(BUF)
                total += len(BUF)
        elif mode == b'RECV':
            while time.monotonic() < end:
                d = conn.recv(262144)
                if not d: break
                total += len(d)
        dt = time.monotonic() - t0
        with lock:
            results.append((mode.decode(), total, dt))
    except Exception:
        pass
    finally:
        conn.close()

def run_round(label, port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', port))
    s.listen(8)
    s.settimeout(8)
    results = []
    lock = threading.Lock()
    threads = []
    t_start = None
    for _ in range(4):
        try:
            c, a = s.accept()
            if t_start is None: t_start = time.monotonic()
            th = threading.Thread(target=handle, args=(c, a, results, lock))
            th.start()
            threads.append(th)
        except Exception:
            break
    for th in threads: th.join()
    s.close()
    if results:
        tot = sum(r[1] for r in results)
        dt = max(r[2] for r in results)
        print(f"{label} ({len(results)} streams): {tot/1e6:.1f} MB in {dt:.2f}s = {tot*8/dt/1e6:.1f} Mbps", flush=True)
    else:
        print(f"{label}: NO_CONNS", flush=True)

run_round("RX_4S", 20001)
run_round("TX_4S", 20002)
