from pathlib import Path
import sys,hashlib,difflib,subprocess,zlib
R,B,A,G,H2,A2=map(Path,sys.argv[1:])
sys.path.insert(0,str(R/'build-01a291a2-r2'))
from boot_read import parse,cpio,sha
orig=(A/'ROLE03-97b50ce6.img').read_bytes()
assert sha(orig)=='97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40'
base=[b for n,f,b,*_ in cpio(zlib.decompress(parse(orig)['ramdisk'],31)) if n=='lib/modules/tcpm.ko']
assert base==[(G/'new.ko').read_bytes()]
(H2/'tcpm.ko').write_bytes(base[0])
rel=Path('drivers/usb/typec/tcpm/tcpm.c')
p=(G/'patched.c').read_text()
assert sha(p.encode())=='03514a4cf22951eead4cbfdd0784c8e9554ca0e90aee1e54998639bd68e4fbc3'
def sub(text,old,new):
 assert text.count(old)==1,old
 return text.replace(old,new)
x=sub(p,'	bool send_discover;\n','	bool send_discover;\n	unsigned long host_role_deadline;\n')
x=sub(x,'	port->data_role = data;\n','''	port->data_role = data;
	if (usb_role == USB_ROLE_HOST)
		port->host_role_deadline = jiffies + msecs_to_jiffies(PD_ROLE_SWAP_TIMEOUT);
''')
x=sub(x,'''static void tcpm_reset_port(struct tcpm_port *port)
{
''','''static void tcpm_reset_port(struct tcpm_port *port)
{
	port->send_discover = false;
	port->send_discover_prime = false;
	hrtimer_cancel(&port->send_discover_timer);
''')
x=sub(x,'''	tcpm_send_vdm(port, USB_SID_PD, CMD_DISCOVER_IDENT, NULL, 0, port->tx_sop_type);
''','''	/*
	 * A DRD controller can queue its switch to host and return while
	 * the USB core is still in reset. Discovery can bind a partner
	 * driver that immediately reconfigures the shared PHY. Do not
	 * start SOP discovery on a sink/DFP until the switch reports host.
	 * Leave cable discovery and the PD state machine independent.
	 */
	if (port->state == SNK_READY && port->data_role == TYPEC_HOST &&
	    port->typec_caps.data == TYPEC_PORT_DRD && port->role_sw &&
	    port->tx_sop_type == TCPC_TX_SOP &&
	    usb_role_switch_get_role(port->role_sw) != USB_ROLE_HOST) {
		if (time_before(jiffies, port->host_role_deadline)) {
			tcpm_log(port, "Deferring SOP discovery until USB host role");
			mod_send_discover_delayed_work(port, SEND_DISCOVER_RETRY_MS);
		} else {
			port->send_discover = false;
			dev_err(port->dev, "USB host role timed out before SOP discovery\\n");
		}
		goto unlock;
	}

	tcpm_send_vdm(port, USB_SID_PD, CMD_DISCOVER_IDENT, NULL, 0, port->tx_sop_type);
''')
patch=''.join(difflib.unified_diff(p.splitlines(True),x.splitlines(True),'a/'+str(rel),'b/'+str(rel)))
f=A2/'0003-tcpm-host-before-discovery.patch'
if f.exists(): assert f.read_text()==patch
else:f.write_text(patch)
proof=H2/'proof'
(proof/rel).parent.mkdir(parents=True,exist_ok=True)
(proof/rel).write_text(p)
for rev in (False,True,False):
 subprocess.run(['patch','-F0','--batch','--no-backup-if-mismatch','-p1']+(['-R'] if rev else []),cwd=proof,input=patch.encode(),check=True)
 assert (proof/rel).read_text()==(p if rev else x)
print('base',sha(p.encode()),'patched',sha(x.encode()),'patch',sha(patch.encode()))
