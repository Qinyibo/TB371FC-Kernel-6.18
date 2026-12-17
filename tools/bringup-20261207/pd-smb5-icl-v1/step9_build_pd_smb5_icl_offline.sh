#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/tb371fc-sync-full-build/src
OUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
export PATH="$LLVM_BIN:$PATH"

WORK=/var/tmp/tb371fc-pd-icl-offline
rm -rf "$WORK"
mkdir -p "$WORK/mod"
cp "$SRC/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c" "$WORK/qcom_pmic_typec_port.c"

python3 - <<'PY'
p = '/var/tmp/tb371fc-pd-icl-offline/qcom_pmic_typec_port.c'
s = open(p).read()

# 1. Add #include <linux/of.h> and SMB5 register defines + board-scoped helpers right before qcom_pmic_typec_port_set_vbus
assert '#include <linux/platform_device.h>' in s
s = s.replace('#include <linux/platform_device.h>',
              '#include <linux/of.h>\n#include <linux/platform_device.h>', 1)

t_setvbus = 'static int qcom_pmic_typec_port_set_vbus(struct tcpc_dev *tcpc, bool on, bool sink)'
r_smb5 = '''#define TB371FC_SMB5_PERPH_TYPE\t\t0x1004
#define TB371FC_SMB5_CHGR_TYPE\t\t0x02
#define TB371FC_SMB5_AICL_ICL_STATUS\t0x1108
#define TB371FC_SMB5_USBIN_CMD_IL\t0x1340
#define TB371FC_SMB5_USBIN_SUSPEND_BIT\tBIT(0)
#define TB371FC_SMB5_USBIN_ICL_CFG\t0x1370
#define TB371FC_SMB5_ICL_STEP_MA\t50U
#define TB371FC_SMB5_SAFE_ICL_MA\t500U
#define TB371FC_SMB5_MAX_ICL_MA\t\t3000U

static bool tb371fc_smb5_verify(struct pmic_typec_port *port)
{
\tunsigned int kind = 0;

\tif (!of_machine_is_compatible("lenovo,tb371fc"))
\t\treturn false;
\tif (regmap_read(port->regmap, TB371FC_SMB5_PERPH_TYPE, &kind))
\t\treturn false;
\treturn kind == TB371FC_SMB5_CHGR_TYPE;
}

static int tb371fc_smb5_set_icl_ma(struct pmic_typec_port *port,
\t\t\t\t   struct tcpc_dev *tcpc, u32 req_ma)
{
\tbool fixed_5v_only = fwnode_property_read_bool(tcpc->fwnode,
\t\t\t\t\t\t       "lenovo,fixed-5v-test-only");
\tu32 cap_ma = fixed_5v_only ? TB371FC_SMB5_SAFE_ICL_MA : TB371FC_SMB5_MAX_ICL_MA;
\tu32 target_ma = min(req_ma, cap_ma);
\tu8 code = target_ma / TB371FC_SMB5_ICL_STEP_MA;
\tunsigned int cfg_rb = 0, aicl_rb = 0;
\tint ret;

\tif (!tb371fc_smb5_verify(port))
\t\treturn -ENODEV;

\tret = regmap_write(port->regmap, TB371FC_SMB5_USBIN_ICL_CFG, code);
\tif (ret)
\t\treturn ret;

\tret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_ICL_CFG, &cfg_rb);
\tif (ret)
\t\treturn ret;
\tif ((u8)cfg_rb != code)
\t\treturn -EIO;

\tregmap_read(port->regmap, TB371FC_SMB5_AICL_ICL_STATUS, &aicl_rb);
\tdev_dbg(port->dev, "tb371fc smb5 icl req=%umA target=%umA cfg=%umA aicl=%umA\\n",
\t\treq_ma, target_ma, (u32)cfg_rb * TB371FC_SMB5_ICL_STEP_MA,
\t\t(u32)aicl_rb * TB371FC_SMB5_ICL_STEP_MA);
\treturn 0;
}

static int tb371fc_smb5_set_sink(struct pmic_typec_port *port,
\t\t\t\t struct tcpc_dev *tcpc, bool sink)
{
\tunsigned int val = sink ? 0 : TB371FC_SMB5_USBIN_SUSPEND_BIT;
\tunsigned int rb = 0;
\tint ret;

\tif (!tb371fc_smb5_verify(port))
\t\treturn 0;

\tif (!sink)
\t\ttb371fc_smb5_set_icl_ma(port, tcpc, TB371FC_SMB5_SAFE_ICL_MA);

\tret = regmap_update_bits(port->regmap, TB371FC_SMB5_USBIN_CMD_IL,
\t\t\t\t TB371FC_SMB5_USBIN_SUSPEND_BIT, val);
\tif (ret)
\t\treturn ret;
\tret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_CMD_IL, &rb);
\tif (ret)
\t\treturn ret;
\tif ((rb & TB371FC_SMB5_USBIN_SUSPEND_BIT) != val)
\t\treturn -EIO;
\treturn 0;
}

static int qcom_pmic_typec_port_set_current_limit(struct tcpc_dev *tcpc,
\t\t\t\t\t\t  u32 max_ma, u32 mv)
{
\tstruct pmic_typec *tcpm = tcpc_to_tcpm(tcpc);
\tstruct pmic_typec_port *port = tcpm->pmic_typec_port;
\tint ret;

\tmutex_lock(&port->vbus_lock);
\tret = tb371fc_smb5_set_icl_ma(port, tcpc, max_ma);
\tmutex_unlock(&port->vbus_lock);
\treturn ret;
}

''' + t_setvbus
assert t_setvbus in s
s = s.replace(t_setvbus, r_smb5, 1)

# 2. Wire tb371fc_smb5_set_sink into qcom_pmic_typec_port_set_vbus
t_vbus_body = '''\tmutex_lock(&pmic_typec_port->vbus_lock);
\tif (pmic_typec_port->vbus_enabled == on)
\t\tgoto done;'''
r_vbus_body = '''\tmutex_lock(&pmic_typec_port->vbus_lock);
\tret = tb371fc_smb5_set_sink(pmic_typec_port, tcpc, sink);
\tif (ret)
\t\tgoto done;
\tif (pmic_typec_port->vbus_enabled == on)
\t\tgoto done;'''
assert t_vbus_body in s
s = s.replace(t_vbus_body, r_vbus_body, 1)

# 3. Wire tcpm->tcpc.set_current_limit in qcom_pmic_typec_port_probe
t_probe_wire = '\ttcpm->tcpc.set_vbus = qcom_pmic_typec_port_set_vbus;'
r_probe_wire = '''\ttcpm->tcpc.set_vbus = qcom_pmic_typec_port_set_vbus;
\tif (of_machine_is_compatible("lenovo,tb371fc"))
\t\ttcpm->tcpc.set_current_limit = qcom_pmic_typec_port_set_current_limit;'''
assert t_probe_wire in s
s = s.replace(t_probe_wire, r_probe_wire, 1)

open(p, 'w').write(s)
print('Patched qcom_pmic_typec_port.c cleanly!')
PY

diff -u --label a/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c --label b/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c \
  "$SRC/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c" "$WORK/qcom_pmic_typec_port.c" \
  > "$SCRATCH/pd-smb5-icl-v1-offline.patch" || true

cp "$SRC/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c" "$WORK/orig.c"
patch --dry-run -p1 -i "$SCRATCH/pd-smb5-icl-v1-offline.patch" "$WORK/orig.c"

cp "$WORK/qcom_pmic_typec_port.c" "$WORK/mod/"
cp "$SRC/drivers/usb/typec/tcpm/qcom/"*.h "$WORK/mod/"
cat <<'MF' > "$WORK/mod/Makefile"
ccflags-y += -I$(srctree)/drivers/usb/typec/tcpm/qcom
obj-m += qcom_pmic_typec_port.o
MF
make -C "$SRC" O="$OUT" M="$WORK/mod" ARCH=arm64 LLVM=1 LLVM_IAS=1 qcom_pmic_typec_port.o
sha256sum "$WORK/mod/qcom_pmic_typec_port.o" "$SCRATCH/pd-smb5-icl-v1-offline.patch"
