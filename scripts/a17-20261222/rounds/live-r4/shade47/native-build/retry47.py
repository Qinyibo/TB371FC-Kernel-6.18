from fetch47 import *
pending=[];done=set()
for f in sorted((d/'logs').glob('*.txt')):
 for l in f.read_text(encoding='utf-8').splitlines():
  if l.startswith('error ') and l.split()[1] not in pending:pending.append(l.split()[1])
  if l.startswith('ok '):done.add(l.split()[1])
sel=[k for k in pending if k not in done and not st(k).exists() and not st(k).with_name(st(k).name+'.partial').exists()]
print('STARTED',len(sel),flush=True)
with (d/'logs'/(sys.argv[1]+'.txt')).open('x',encoding='utf-8') as f:
 for k in sel:
  try:result=get(k);msg='ok '+k+' '+' '.join(map(str,result))
  except Exception as ex:msg='error '+k+' '+repr(ex)
  print(msg,file=f,flush=True);print(msg[:76],flush=True)
  if 'QuotaFailure' in msg or '429' in msg[:100]:time.sleep(70)
  elif k!=sel[-1]:time.sleep(7)
