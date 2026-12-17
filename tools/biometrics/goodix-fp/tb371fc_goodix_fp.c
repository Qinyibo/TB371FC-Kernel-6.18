// SPDX-License-Identifier: GPL-2.0
/*
 * Goodix fingerprint platform driver (/dev/goodix_fp) for Lenovo TB371FC
 * (SM8250 / ACK 6.18.65).
 *
 * Hardware bindings verified against stock DTBO 2/7 & mainline SM8250 PM8150L:
 *   - compatible: "goodix,fingerprint"
 *   - fp-gpio-irq: TLMM GPIO 23 (rising edge IRQ)
 *   - fp-gpio-reset: TLMM GPIO 85 (active-low reset pulse)
 *   - goodix_vdd-supply: PM8150L LDO11 (vreg_l11c_3p0, 3.0V)
 *
 * IOCTL and Netlink protocol verified against stock /vendor/lib64/libgf_hal.so.
 */

#include <linux/atomic.h>
#include <linux/delay.h>
#include <linux/fs.h>
#include <linux/gpio/consumer.h>
#include <linux/interrupt.h>
#include <linux/ioctl.h>
#include <linux/kref.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/netlink.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/rcupdate.h>
#include <linux/regulator/consumer.h>
#include <linux/skbuff.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <net/sock.h>

#define GF_DEV_NAME          "goodix_fp"
#define GF_NETLINK_PROTO     25
#define GF_NET_EVENT_IRQ     1

#define GF_IOC_MAGIC         'g'
#define GF_IOC_INIT          _IOR(GF_IOC_MAGIC, 0, u8)
#define GF_IOC_EXIT          _IO(GF_IOC_MAGIC, 1)
#define GF_IOC_RESET         _IO(GF_IOC_MAGIC, 2)
#define GF_IOC_ENABLE_IRQ    _IO(GF_IOC_MAGIC, 3)
#define GF_IOC_DISABLE_IRQ   _IO(GF_IOC_MAGIC, 4)
#define GF_IOC_ENABLE_POWER  _IO(GF_IOC_MAGIC, 7)
#define GF_IOC_DISABLE_POWER _IO(GF_IOC_MAGIC, 8)
#define GF_IOC_GET_FW_INFO   _IOR(GF_IOC_MAGIC, 11, u8)

struct tb_gf_dev {
	struct device *dev;
	struct miscdevice misc;
	struct regulator *vdd;
	struct gpio_desc *reset_gpio;
	int irq;
	struct kref refs;
	struct mutex lock;
	bool removed;
	bool power_on;
	bool irq_enabled;
	struct sock *nl_sk;
	atomic_t nl_pid;
};

static void gf_free(struct kref *refs)
{
	kfree(container_of(refs, struct tb_gf_dev, refs));
}

static void gf_put(void *data)
{
	struct tb_gf_dev *gf = data;

	kref_put(&gf->refs, gf_free);
}

static void gf_send_netlink(struct tb_gf_dev *gf, u8 msg)
{
	int pid = atomic_read(&gf->nl_pid);
	struct sk_buff *skb;
	struct nlmsghdr *nlh;

	if (!gf->nl_sk || pid <= 0)
		return;

	skb = nlmsg_new(1, GFP_ATOMIC);
	if (!skb)
		return;

	nlh = nlmsg_put(skb, 0, 0, NLMSG_DONE, 1, 0);
	if (!nlh) {
		kfree_skb(skb);
		return;
	}
	*(u8 *)nlmsg_data(nlh) = msg;
	NETLINK_CB(skb).dst_group = 0;

	netlink_unicast(gf->nl_sk, skb, pid, MSG_DONTWAIT);
}

static void gf_nl_recv(struct sk_buff *skb)
{
	struct tb_gf_dev *gf;
	u32 portid;

	if (skb->len < nlmsg_total_size(0))
		return;
	portid = nlmsg_hdr(skb)->nlmsg_pid;
	if (!portid)
		return;

	/* The receiving kernel socket owns skb during the Netlink callback. */
	rcu_read_lock();
	gf = rcu_dereference(skb->sk->sk_user_data);
	if (gf)
		atomic_set(&gf->nl_pid, portid);
	rcu_read_unlock();
}

static void gf_nl_release(struct tb_gf_dev *gf)
{
	rcu_assign_pointer(gf->nl_sk->sk_user_data, NULL);
	synchronize_rcu();
	netlink_kernel_release(gf->nl_sk);
}

static irqreturn_t gf_irq_handler(int irq, void *data)
{
	struct tb_gf_dev *gf = data;

	gf_send_netlink(gf, GF_NET_EVENT_IRQ);
	return IRQ_HANDLED;
}

static int gf_power_on(struct tb_gf_dev *gf)
{
	int ret = 0;

	if (gf->power_on)
		return 0;
	if (gf->vdd) {
		ret = regulator_enable(gf->vdd);
		if (ret) {
			dev_err(gf->dev, "goodix_fp: regulator_enable failed: %d\n", ret);
			return ret;
		}
	}
	msleep(10);
	gf->power_on = true;
	return 0;
}

static void gf_power_off(struct tb_gf_dev *gf)
{
	if (!gf->power_on)
		return;
	if (gf->reset_gpio)
		gpiod_set_value_cansleep(gf->reset_gpio, 0);
	if (gf->vdd)
		regulator_disable(gf->vdd);
	gf->power_on = false;
}

static void gf_hw_reset(struct tb_gf_dev *gf, unsigned int delay_ms)
{
	if (!gf->reset_gpio)
		return;
	gpiod_set_value_cansleep(gf->reset_gpio, 0);
	msleep(10);
	gpiod_set_value_cansleep(gf->reset_gpio, 1);
	msleep(delay_ms ? delay_ms : 10);
}

static void gf_enable_irq_locked(struct tb_gf_dev *gf)
{
	if (gf->irq > 0 && !gf->irq_enabled) {
		enable_irq(gf->irq);
		gf->irq_enabled = true;
	}
}

static void gf_disable_irq_locked(struct tb_gf_dev *gf)
{
	if (gf->irq > 0 && gf->irq_enabled) {
		disable_irq_nosync(gf->irq);
		gf->irq_enabled = false;
	}
}

static long gf_ioctl(struct file *filp, unsigned int cmd, unsigned long arg)
{
	struct tb_gf_dev *gf = filp->private_data;
	int ret = 0;

	if (_IOC_TYPE(cmd) != GF_IOC_MAGIC)
		return -ENOTTY;

	mutex_lock(&gf->lock);
	if (gf->removed) {
		ret = -ENODEV;
		goto unlock;
	}
	switch (cmd) {
	case GF_IOC_INIT: {
		u8 nl_proto = GF_NETLINK_PROTO;

		ret = gf_power_on(gf);
		if (!ret)
			gf_hw_reset(gf, 10);
		if (copy_to_user((void __user *)arg, &nl_proto, sizeof(nl_proto)))
			ret = -EFAULT;
		break;
	}
	case GF_IOC_EXIT:
		gf_disable_irq_locked(gf);
		break;
	case GF_IOC_RESET:
		gf_hw_reset(gf, 10);
		break;
	case GF_IOC_ENABLE_IRQ:
		gf_enable_irq_locked(gf);
		break;
	case GF_IOC_DISABLE_IRQ:
		gf_disable_irq_locked(gf);
		break;
	case GF_IOC_ENABLE_POWER:
		ret = gf_power_on(gf);
		break;
	case GF_IOC_DISABLE_POWER:
		gf_power_off(gf);
		break;
	case GF_IOC_GET_FW_INFO: {
		u8 fw = 0;

		if (copy_to_user((void __user *)arg, &fw, sizeof(fw)))
			ret = -EFAULT;
		break;
	}
	default:
		/* Stock HAL expects success for unimplemented Goodix commands. */
		break;
	}
unlock:
	mutex_unlock(&gf->lock);
	return ret;
}

static int gf_open(struct inode *inode, struct file *filp)
{
	struct tb_gf_dev *gf = container_of(filp->private_data, struct tb_gf_dev, misc);

	kref_get(&gf->refs);
	filp->private_data = gf;
	return 0;
}

static int gf_release(struct inode *inode, struct file *filp)
{
	gf_put(filp->private_data);
	return 0;
}

static const struct file_operations gf_fops = {
	.owner = THIS_MODULE,
	.open = gf_open,
	.release = gf_release,
	.unlocked_ioctl = gf_ioctl,
	.compat_ioctl = gf_ioctl,
};

static int tb_gf_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct tb_gf_dev *gf;
	struct gpio_desc *irq_gpio;
	struct netlink_kernel_cfg nl_cfg = {
		.input = gf_nl_recv,
	};
	int ret;

	gf = kzalloc(sizeof(*gf), GFP_KERNEL);
	if (!gf)
		return -ENOMEM;

	kref_init(&gf->refs);
	ret = devm_add_action_or_reset(dev, gf_put, gf);
	if (ret)
		return ret;

	gf->dev = dev;
	mutex_init(&gf->lock);
	atomic_set(&gf->nl_pid, 0);

	gf->vdd = devm_regulator_get_optional(dev, "goodix_vdd");
	if (IS_ERR(gf->vdd)) {
		ret = PTR_ERR(gf->vdd);
		if (ret == -ENODEV)
			gf->vdd = NULL;
		else
			return dev_err_probe(dev, ret, "failed to get goodix_vdd\n");
	}

	gf->reset_gpio = devm_gpiod_get(dev, "fp-reset", GPIOD_OUT_LOW);
	if (IS_ERR(gf->reset_gpio))
		return dev_err_probe(dev, PTR_ERR(gf->reset_gpio), "failed to get fp-reset gpio\n");

	irq_gpio = devm_gpiod_get(dev, "fp-irq", GPIOD_IN);
	if (IS_ERR(irq_gpio))
		return dev_err_probe(dev, PTR_ERR(irq_gpio), "failed to get fp-irq gpio\n");

	gf->irq = gpiod_to_irq(irq_gpio);
	if (gf->irq < 0)
		return dev_err_probe(dev, gf->irq, "failed to map fp-irq to irq\n");

	ret = devm_request_irq(dev, gf->irq, gf_irq_handler,
			       IRQF_TRIGGER_RISING | IRQF_NO_AUTOEN,
			       GF_DEV_NAME, gf);
	if (ret)
		return dev_err_probe(dev, ret, "failed to request irq %d\n", gf->irq);

	gf->nl_sk = netlink_kernel_create(&init_net, GF_NETLINK_PROTO, &nl_cfg);
	if (!gf->nl_sk)
		return dev_err_probe(dev, -ENOMEM, "failed to create netlink protocol %d\n",
				     GF_NETLINK_PROTO);
	rcu_assign_pointer(gf->nl_sk->sk_user_data, gf);

	gf->misc.minor = MISC_DYNAMIC_MINOR;
	gf->misc.name = GF_DEV_NAME;
	gf->misc.fops = &gf_fops;
	gf->misc.mode = 0660;

	ret = misc_register(&gf->misc);
	if (ret) {
		gf_nl_release(gf);
		return dev_err_probe(dev, ret, "misc_register failed\n");
	}

	platform_set_drvdata(pdev, gf);
	dev_info(dev, "goodix_fp: probed (/dev/%s, irq=%d, vdd=%s)\n",
		 GF_DEV_NAME, gf->irq, gf->vdd ? "yes" : "none");
	return 0;
}

static void tb_gf_remove(struct platform_device *pdev)
{
	struct tb_gf_dev *gf = platform_get_drvdata(pdev);

	if (!gf)
		return;
	misc_deregister(&gf->misc);
	mutex_lock(&gf->lock);
	gf->removed = true;
	gf_disable_irq_locked(gf);
	synchronize_irq(gf->irq);
	gf_power_off(gf);
	mutex_unlock(&gf->lock);
	gf_nl_release(gf);
}

static const struct of_device_id tb_gf_of_match[] = {
	{ .compatible = "goodix,fingerprint" },
	{ }
};
MODULE_DEVICE_TABLE(of, tb_gf_of_match);

static struct platform_driver tb_gf_driver = {
	.driver = {
		.name = "tb371fc-goodix-fp",
		.of_match_table = tb_gf_of_match,
	},
	.probe = tb_gf_probe,
	.remove = tb_gf_remove,
};
module_platform_driver(tb_gf_driver);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC Goodix fingerprint platform driver (/dev/goodix_fp)");
