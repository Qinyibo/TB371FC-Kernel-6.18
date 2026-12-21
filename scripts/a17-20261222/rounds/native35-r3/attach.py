"""Reproduce the 10A USB ownership candidate from the verified NET35 source subset."""
from pathlib import Path
import hashlib,difflib
HERE=Path(__file__).resolve().parent
D=HERE/'attach'
old=D/'old'/'drivers'/'usb'
new=D/'new'/'drivers'/'usb'
def transform(path, pairs):
    src=(old/path).read_bytes().decode() if (old/path).exists() else ''
    for search,replace in pairs:
        if search:
            assert src.count(search)==1,(path,search,src.count(search))
            src=src.replace(search,replace)
        else:
            assert not src
            src=replace
    (new/path).write_bytes(src.encode())
def add(before,extra):
    return (before,extra+before)
def after(mark,extra):
    return (mark,mark+extra)
transform('dwc3/core.h',[
  add(' * @role_sw: usb_role_switch handle\n',''' * @role_controls_vbus: USB_ROLE_NONE parks the peripheral without driving data
 * @device_vbus: a device session was explicitly requested by the role switch
'''),
  ('\tu32\t\t\twakeup_pending_funcs;\n\n\tANDROID_KABI_RESERVE(1);','''\tu32\t\t\twakeup_pending_funcs;

\tANDROID_KABI_USE2(1, bool role_controls_vbus, bool device_vbus);''')
])
transform('dwc3/drd.c',[
  add('\tdwc3_pre_set_role(dwc, role);\n','''\tif (dwc->role_controls_vbus)
\t\tWRITE_ONCE(dwc->device_vbus, role == USB_ROLE_DEVICE);
'''),
  add('\tspin_unlock_irqrestore(&dwc->lock, flags);\n\treturn role;','''\tif (dwc->role_controls_vbus && role == USB_ROLE_DEVICE &&
\t    !READ_ONCE(dwc->device_vbus))
\t\trole = USB_ROLE_NONE;
'''),
  after('''\t\tdwc->role_switch_default_mode = USB_DR_MODE_PERIPHERAL;
\t\tmode = DWC3_GCTL_PRTCAP_DEVICE;
''','''\t\t/* The TB371FC PMIC shares D+/D- with the peripheral for BC1.2. */
\t\tdwc->role_controls_vbus = of_machine_is_compatible("lenovo,tb371fc");
''')
])
transform('dwc3/core.c',[
  add('''out:
\tpm_runtime_mark_last_busy(dwc->dev);
\tpm_runtime_put_autosuspend(dwc->dev);
\tmutex_unlock(&dwc->mutex);'''.replace('out:\n',''),'''	/*
	 * An idle peripheral and an attached UFP share PRTCAP_DEVICE.
	 * Update VBUS even without a mode change. The mode worker owns the
	 * gadget lifetime and the UDC core serializes this with bind/unbind.
	 */
	if (dwc->role_controls_vbus && dwc->gadget &&
	    desired_dr_role == DWC3_GCTL_PRTCAP_DEVICE &&
	    dwc->current_dr_role == DWC3_GCTL_PRTCAP_DEVICE)
		usb_udc_vbus_handler(dwc->gadget, READ_ONCE(dwc->device_vbus));
''')
])
transform('dwc3/gadget.c',[
  add('\tdwc->softconnect = is_on;\n','''\t/* A userspace bind can precede the first VBUS event. */
\tif (is_on && dwc->role_controls_vbus && !READ_ONCE(dwc->device_vbus))
\t\tis_on = 0;
'''),
  ('\tif (!dwc->gadget_driver || !dwc->softconnect)\n','''\tif (!dwc->gadget_driver || !dwc->softconnect ||
\t    (dwc->role_controls_vbus && !READ_ONCE(dwc->device_vbus)))
''')
])
tc='typec/tcpm/'
transform(tc+'bc12.h',[('','''/* SPDX-License-Identifier: GPL-2.0 */
#ifndef __USB_TCPM_BC12_H
#define __USB_TCPM_BC12_H

struct device;
struct tcpc_dev;
struct tcpm_port;

/*
 * Read the attach's POWER_SUPPLY_USB_TYPE_* without changing charger
 * policy. -EAGAIN means a valid cable is still being classified. Other
 * errors never authorize a new device role. Keep struct tcpc_dev intact.
 */
typedef int (*tcpm_bc12_type_fn)(struct tcpc_dev *tcpc);

struct tcpm_port *tcpm_register_port_bc12(struct device *dev, struct tcpc_dev *tcpc,
					  tcpm_bc12_type_fn get_bc12_type);

#endif
''')])
transform(tc+'qcom/qcom_pmic_typec.h',[
  add('#define tcpc_to_tcpm', 'int tb371fc_get_bc12_type(struct tcpc_dev *tcpc);\n\n')
])
transform(tc+'qcom/qcom_pmic_typec.c',[
  add('#include "qcom_pmic_typec.h"', '#include "../bc12.h"\n'),
  ('\ttcpm->tcpm_port = tcpm_register_port(tcpm->dev, &tcpm->tcpc);','''\tif (of_machine_is_compatible("lenovo,tb371fc"))
\t\ttcpm->tcpm_port = tcpm_register_port_bc12(tcpm->dev, &tcpm->tcpc,
\t\t\t\t\t\t\t  tb371fc_get_bc12_type);
\telse
\t\ttcpm->tcpm_port = tcpm_register_port(tcpm->dev, &tcpm->tcpc);''')
])
transform(tc+'qcom/qcom_pmic_typec_port.c',[
  add('#include <linux/regmap.h>','#include <linux/power_supply.h>\n'),
  add('static void tb371fc_smb5_apsd_work(struct work_struct *work)',r'''/*
 * USB data eligibility only. The independent current-limit worker must
 * still verify the active request, CC, APSD and all power ceilings.
 */
int tb371fc_get_bc12_type(struct tcpc_dev *tcpc)
{
	struct pmic_typec_port *port = tcpc_to_tcpm(tcpc)->pmic_typec_port;
	unsigned int legacy, status, result;
	int ret;

	mutex_lock(&port->vbus_lock);
	ret = tb371fc_smb5_verify(port);
	if (ret)
		goto out;

	ret = tb371fc_smb5_default_rp(port);
	if (ret <= 0) {
		if (!ret)
			ret = -ENOTCONN;
		goto out;
	}

	ret = regmap_read(port->regmap, TB371FC_SMB5_APSD_STATUS, &status);
	if (ret)
		goto out;
	if (!(status & TB371FC_SMB5_APSD_DONE_BIT)) {
		ret = -EAGAIN;
		goto out;
	}

	ret = regmap_read(port->regmap, TB371FC_SMB5_APSD_RESULT, &result);
	if (ret)
		goto out;
	ret = regmap_read(port->regmap, port->base + LEGACY_CABLE_STATUS_REG, &legacy);
	if (ret)
		goto out;

	switch (result & TB371FC_SMB5_APSD_RESULT_MASK) {
	case TB371FC_SMB5_APSD_SDP_BIT:
		ret = POWER_SUPPLY_USB_TYPE_SDP;
		break;
	case TB371FC_SMB5_APSD_CDP_BIT:
		ret = POWER_SUPPLY_USB_TYPE_CDP;
		break;
	case TB371FC_SMB5_APSD_DCP_BIT:
	case TB371FC_SMB5_APSD_DCP_BIT | TB371FC_SMB5_APSD_QC_2P0_BIT:
	case TB371FC_SMB5_APSD_DCP_BIT | TB371FC_SMB5_APSD_QC_3P0_BIT:
		/* A native Type-C partner might still offer data via PD. */
		ret = legacy & TYPEC_LEGACY_CABLE_STATUS ?
			POWER_SUPPLY_USB_TYPE_DCP : POWER_SUPPLY_USB_TYPE_UNKNOWN;
		break;
	default:
		ret = POWER_SUPPLY_USB_TYPE_UNKNOWN;
		break;
	}
out:
	mutex_unlock(&port->vbus_lock);
	return ret;
}

''')
])
transform(tc+'tcpm.c',[
  after('#include <linux/usb/tcpm.h>\n','\n#include "bc12.h"\n'),
  after('\tstruct kthread_worker *wq;\n','''\tstruct kthread_delayed_work bc12_work;
\ttcpm_bc12_type_fn get_bc12_type;
\tunsigned long bc12_deadline;
\tbool bc12_pending;
'''),
  add('static int tcpm_set_roles(struct tcpm_port *port, bool attached, int state,',r'''/*
 * Some ports share D+/D- between a charger detector and a USB peripheral.
 * Keep PD, CC and orientation processing independent. Only the USB device
 * role waits for detection. Timeout is a data fallback, never a power vote.
 */
#define TCPM_BC12_POLL_MS	35
#define TCPM_BC12_TIMEOUT_MS	1250

static void tcpm_bc12_work(struct kthread_work *work)
{
	struct tcpm_port *port = container_of(work, struct tcpm_port, bc12_work.work);
	int type, ret;

	mutex_lock(&port->lock);
	if (!port->bc12_pending || !port->registered)
		goto out;

	port->bc12_pending = false;
	if (!port->attached || !port->vbus_present || tcpm_port_is_disconnected(port) ||
	    port->pwr_role != TYPEC_SINK || port->data_role != TYPEC_DEVICE)
		goto out;

	if (port->pd_capable ||
	    (port->polarity ? port->cc2 : port->cc1) != TYPEC_CC_RP_DEF)
		type = POWER_SUPPLY_USB_TYPE_C;
	else
		type = port->get_bc12_type(port->tcpc);

	if (type < 0 && time_before(jiffies, port->bc12_deadline)) {
		port->bc12_pending = true;
		kthread_queue_delayed_work(port->wq, &port->bc12_work,
					   msecs_to_jiffies(TCPM_BC12_POLL_MS));
		goto out;
	}

	if ((type < 0 && type != -EAGAIN) || type == POWER_SUPPLY_USB_TYPE_DCP) {
		dev_info(port->dev, "BC1.2 data idle, type=%d\n", type);
		goto out;
	}

	ret = usb_role_switch_set_role(port->role_sw, USB_ROLE_DEVICE);
	if (ret)
		dev_err(port->dev, "BC1.2 USB role failed: %d\n", ret);
	else
		dev_info(port->dev, "BC1.2 data ready, type=%d\n", type);
out:
	mutex_unlock(&port->lock);
}

'''),
  ('\tenum typec_orientation orientation;\n\tenum usb_role usb_role;\n\tint ret;', '''\tenum typec_orientation orientation;
\tenum usb_role usb_role;
\tbool defer_usb;
\tint ret;'''),
  add('\tret = tcpm_mux_set(port, state, usb_role, orientation);\n','''\tdefer_usb = port->get_bc12_type && port->role_sw && attached && !port->attached &&
\t\t    port->state == SNK_ATTACHED && usb_role == USB_ROLE_DEVICE &&
\t\t    role == TYPEC_SINK &&
\t\t    (port->polarity ? port->cc2 : port->cc1) == TYPEC_CC_RP_DEF;
\tport->bc12_pending = false;
\tif (defer_usb)
\t\tusb_role = USB_ROLE_NONE;

'''),
  after('\tport->data_role = data;\n\ttypec_set_data_role(port->typec_port, data);\n\ttypec_set_pwr_role(port->typec_port, role);\n', '''
\tif (defer_usb) {
\t\tport->bc12_deadline = jiffies + msecs_to_jiffies(TCPM_BC12_TIMEOUT_MS);
\t\tport->bc12_pending = true;
\t\tkthread_mod_delayed_work(port->wq, &port->bc12_work, 0);
\t}
'''),
  after('static void tcpm_reset_port(struct tcpm_port *port)\n{\n','\tport->bc12_pending = false;\n'),
  ('struct tcpm_port *tcpm_register_port(struct device *dev, struct tcpc_dev *tcpc)\n{','''struct tcpm_port *tcpm_register_port_bc12(struct device *dev, struct tcpc_dev *tcpc,
\t\t\t\t\t  tcpm_bc12_type_fn get_bc12_type)
{'''),
  after('\tport->tcpc = tcpc;\n','\tport->get_bc12_type = get_bc12_type;\n'),
  after('\tkthread_init_work(&port->state_machine, tcpm_state_machine_work);\n','\tkthread_init_delayed_work(&port->bc12_work, tcpm_bc12_work);\n'),
  add('EXPORT_SYMBOL_GPL(tcpm_register_port);\n','''EXPORT_SYMBOL_GPL(tcpm_register_port_bc12);

struct tcpm_port *tcpm_register_port(struct device *dev, struct tcpc_dev *tcpc)
{
\treturn tcpm_register_port_bc12(dev, tcpc, NULL);
}
'''),
  ('\tport->registered = false;\n\tkthread_destroy_worker(port->wq);','''\tmutex_lock(&port->lock);
\tport->registered = false;
\tport->bc12_pending = false;
\tmutex_unlock(&port->lock);
\tkthread_cancel_delayed_work_sync(&port->bc12_work);
\tkthread_destroy_worker(port->wq);'''),
  ('defer_usb = port->get_bc12_type && port->role_sw && attached && !port->attached &&','defer_usb = port->registered && port->get_bc12_type && port->role_sw &&\\n\\t\\t    attached && !port->attached &&'.replace('\\n','\n').replace('\\t','\t'))
])
chunks=[]
for path in sorted((D/'new').rglob('*')):
    if not path.is_file():continue
    rel=path.relative_to(D/'new').as_posix()
    f=D/'old'/rel
    orig=f.read_bytes() if f.exists() else b''
    nxt=path.read_bytes()
    assert b'\r' not in nxt
    chunks.append(''.join(difflib.unified_diff(orig.decode().splitlines(True),nxt.decode().splitlines(True),fromfile='a/'+rel if f.exists() else '/dev/null',tofile='b/'+rel)))
    print(rel,hashlib.sha256(nxt).hexdigest()[:12])
patch=''.join(chunks).encode()
(D/'bc12-attach.patch').write_bytes(patch)
print(len(patch),'bytes',hashlib.sha256(patch).hexdigest())
