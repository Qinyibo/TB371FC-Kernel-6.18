"""Probe only an existing TLS transport once, then collect non-identifying state."""
from wifi08 import *
w=json.loads((P/'.field.json').read_text())['t']
online=any(x[-1]=='transport_id:'+w and x[1]=='device' for x in [s.split() for s in run('devices','-l').splitlines()] if len(x)>2)
log('original TLS available',online)
if not online:raise SystemExit(4)
t=time.monotonic()
try:
 x=cmd=sh(w,'cat /proc/uptime')
except Exception:
 log('single request timed out/closed',round(time.monotonic()-t,3))
 raise SystemExit(5)
log('first response ms',int((time.monotonic()-t)*1000))
wifiid(w)
snap(w)
