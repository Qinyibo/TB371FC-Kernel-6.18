import unittest, logging
from unittest.mock import patch
import wireless_events as w
class Events(unittest.TestCase):
 def setUp(self):
  self.ob=w.Observer()
  self.link={w.SERIAL:('device','transport_id:41')}
  self.boot=('one','2')
  self.enabled=False
  self.put=0
  self.ep=None
  self.admit=True
  for name,kw in [('devices',dict(side_effect=lambda:self.link.copy())),('identity',dict(side_effect=self.ident)),('call',dict(side_effect=self.fake)),('endpoints',dict(side_effect=lambda _: self.ep)),('verify',dict())]:
   ctx=patch.object(w,name,**kw)
   ctx.start()
   self.addCleanup(ctx.stop)
 def ident(self,link):
  if not self.admit: raise RuntimeError('wrong phone')
  return self.boot
 def fake(self,*args,**kwargs):
  cmd=args[-1]
  if 'settings get' in cmd:return str(int(self.enabled))
  if 'settings put' in cmd:self.enabled=True;self.put+=1;return ''
  if args[0]=='mdns':return ''
  if args[0]=='connect':return 'connected to '+cmd
  raise AssertionError(args)
 def test_boot_transition(self):
  self.ob.changed()
  self.enabled=False
  self.link={}
  self.ob.changed()
  self.link={w.SERIAL:('device','transport_id:42')}
  self.ob.changed()
  self.assertEqual(self.put,1)
  self.boot=('two','3')
  self.link={w.SERIAL:('device','transport_id:43')}
  self.ob.changed()
  self.assertEqual(self.put,2)
 def test_no_target(self):
  self.link={}
  self.ob.changed()
  self.link={w.SERIAL:('device','transport_id:55')}
  self.admit=False
  with self.assertRaises(RuntimeError):self.ob.changed()
  self.assertEqual(self.put,0)
 def test_tls_moved(self):
  self.enabled=True
  self.ob.changed()
  for addr in ['test:9001','test:9002']:
   self.ep=('guid',addr)
   self.link[addr]=('device','transport_id:'+addr[-1])
   self.ob.changed()
   w.verify.assert_called_with(addr,self.boot)
  self.assertEqual(self.put,0)
 def test_boot_changed_during_wait(self):
  w.identity.side_effect=[self.boot,('two','3')]
  with self.assertRaises(RuntimeError):self.ob.changed()
  self.assertEqual(self.put,0)
 def test_unauth_recovery(self):
  with patch.object(w,'call',return_value='List of devices attached\n'+w.SERIAL+' recovery transport_id:12\nother unauthorized transport_id:13'):
   self.assertEqual(self.original_devices(),{})
 def test_no_repeated_enable(self):
  def refused(*a,**kw):
   cmd=a[-1]
   if 'settings get' in cmd:return '0'
   return self.fake(*a,**kw)
  w.call.side_effect=refused
  for _ in range(2):
   with self.assertRaises(RuntimeError):self.ob.changed()
  self.assertEqual(self.put,1)
 original_devices=staticmethod(w.devices)
