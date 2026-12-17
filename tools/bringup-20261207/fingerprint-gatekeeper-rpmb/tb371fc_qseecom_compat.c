// SPDX-License-Identifier: GPL-2.0-only
/*
 * TB371FC QSEECOM + ION compatibility driver for ACK 6.18.65.
 * Bridges legacy /dev/ion and /dev/qseecom ioctl ABIs used by vendor
 * blobs (libQSEEComAPI.so / libgf_ca.so / qseecomd) onto qcom_scm +
 * qcom_tzmem (SHMBridge-registered physically contiguous DMA memory).
 */

#include <linux/atomic.h>
#include <linux/cleanup.h>
#include <linux/delay.h>
#include <linux/dma-buf.h>
#include <linux/dma-mapping.h>
#include <linux/err.h>
#include <linux/file.h>
#include <linux/firmware/qcom/qcom_scm.h>
#include <linux/firmware/qcom/qcom_tzmem.h>
#include <linux/fs.h>
#include <linux/ioctl.h>
#include <linux/kernel.h>
#include <linux/list.h>
#include <linux/miscdevice.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/scatterlist.h>
#include <linux/sched/signal.h>
#include <linux/sizes.h>
#include <linux/slab.h>
#include <linux/spinlock.h>
#include <linux/uaccess.h>
#include <linux/wait.h>

/* ---- ION v2 UAPI (Android 4.14+ libion.so) ---- */
struct tb_ion_allocation_data {
	__u64 len;
	__u32 heap_id_mask;
	__u32 flags;
	__u32 fd;
	__u32 unused;
};

struct tb_ion_heap_query {
	__u32 cnt;
	__u32 reserved0;
	__u64 heaps;
	__u32 reserved1;
	__u32 reserved2;
};

#define TB_ION_IOC_ALLOC      _IOWR('I', 0, struct tb_ion_allocation_data)
#define TB_ION_IOC_HEAP_QUERY _IOWR('I', 8, struct tb_ion_heap_query)

/* ---- QSEECOM UAPI ---- */
#define TB_MAX_ION_FD		4
#define TB_MAX_APP_NAME_SIZE	64

struct tb_qseecom_register_listener_req {
	__u32 listener_id;
	__s32 ifd_data_fd;
	__u64 virt_sb_base;
	__u32 sb_size;
	__u32 pad;
};

struct tb_qseecom_send_cmd_req {
	__u64 cmd_req_buf;
	__u32 cmd_req_len;
	__u32 pad1;
	__u64 resp_buf;
	__u32 resp_len;
	__u32 pad2;
};

struct tb_qseecom_ion_fd_info {
	__s32 fd;
	__u32 cmd_buf_offset;
};

struct tb_qseecom_send_modfd_cmd_req {
	__u64 cmd_req_buf;
	__u32 cmd_req_len;
	__u32 pad1;
	__u64 resp_buf;
	__u32 resp_len;
	struct tb_qseecom_ion_fd_info ifd_data[TB_MAX_ION_FD];
	__u32 pad2;
};

struct tb_qseecom_send_modfd_listener_resp {
	__u64 resp_buf_ptr;
	__u32 resp_len;
	struct tb_qseecom_ion_fd_info ifd_data[TB_MAX_ION_FD];
	__u32 pad;
};

struct tb_qseecom_load_img_req {
	__u32 mdt_len;
	__u32 img_len;
	__s32 ifd_data_fd;
	char img_name[TB_MAX_APP_NAME_SIZE];
	__u32 app_arch;
	__u32 app_id;
};

struct tb_qseecom_set_sb_mem_param_req {
	__s32 ifd_data_fd;
	__u32 pad;
	__u64 virt_sb_base;
	__u32 sb_len;
	__u32 pad2;
};

struct tb_qseecom_qseos_version_req {
	__u32 qseos_version;
};

struct tb_qseecom_qseos_app_load_query {
	char app_name[TB_MAX_APP_NAME_SIZE];
	__u32 app_id;
	__u32 app_arch;
};

#define QSEECOM_IOC_MAGIC 0x97
#define QSEECOM_IOCTL_REGISTER_LISTENER_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 1, struct tb_qseecom_register_listener_req)
#define QSEECOM_IOCTL_UNREGISTER_LISTENER_REQ \
	_IO(QSEECOM_IOC_MAGIC, 2)
#define QSEECOM_IOCTL_SEND_CMD_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 3, struct tb_qseecom_send_cmd_req)
#define QSEECOM_IOCTL_SEND_MODFD_CMD_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 4, struct tb_qseecom_send_modfd_cmd_req)
#define QSEECOM_IOCTL_RECEIVE_REQ \
	_IO(QSEECOM_IOC_MAGIC, 5)
#define QSEECOM_IOCTL_SEND_RESP_REQ \
	_IO(QSEECOM_IOC_MAGIC, 6)
#define QSEECOM_IOCTL_LOAD_APP_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 7, struct tb_qseecom_load_img_req)
#define QSEECOM_IOCTL_SET_MEM_PARAM_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 8, struct tb_qseecom_set_sb_mem_param_req)
#define QSEECOM_IOCTL_UNLOAD_APP_REQ \
	_IO(QSEECOM_IOC_MAGIC, 9)
#define QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 10, struct tb_qseecom_qseos_version_req)
#define QSEECOM_IOCTL_LOAD_APP_V2_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 13, struct tb_qseecom_load_img_req)
#define QSEECOM_IOCTL_APP_LOADED_QUERY_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 15, struct tb_qseecom_qseos_app_load_query)
#define QSEECOM_IOCTL_SEND_MODFD_RESP \
	_IOWR(QSEECOM_IOC_MAGIC, 21, struct tb_qseecom_send_modfd_listener_resp)
#define QSEECOM_IOCTL_SEND_MODFD_CMD_64_REQ \
	_IOWR(QSEECOM_IOC_MAGIC, 35, struct tb_qseecom_send_modfd_cmd_req)
#define QSEECOM_IOCTL_SEND_MODFD_RESP_64 \
	_IOWR(QSEECOM_IOC_MAGIC, 36, struct tb_qseecom_send_modfd_listener_resp)

/* ---- TZ SCM IDs ---- */
#define TZ_OWNER_TZ_APPS		48
#define TZ_OWNER_QSEE_OS		50
#define TZ_SVC_APP_MGR			1
#define TZ_SVC_LISTENER			2
#define TZ_SVC_APP_ID_PLACEHOLDER	0

#define TZ_CMD_APP_START		1
#define TZ_CMD_APP_SHUTDOWN		2
#define TZ_CMD_LOAD_SERV_IMAGE		7
#define TZ_CMD_QSAPP_SEND_DATA		1
#define TZ_CMD_LSTNR_REG		1
#define TZ_CMD_LSTNR_UNREG		2
#define TZ_CMD_LSTNR_RSP		3
#define TZ_CMD_LSTNR_CONT		4

#define QSEOS_RESULT_SUCCESS		0
#define QSEOS_RESULT_INCOMPLETE		1
#define QSEOS_RESULT_BLOCKED_ON_LSTNR	2
#define QSEOS_RESULT_FAILURE		0xFFFFFFFFU

#define QCOM_SCM_ARGS3(a, b, c) (3 | (((a) & 3) << 4) | (((b) & 3) << 6) | (((c) & 3) << 8))
#define QCOM_SCM_ARGS1(a)       (1 | (((a) & 3) << 4))
#define QCOM_SCM_ARGS2(a, b)    (2 | (((a) & 3) << 4) | (((b) & 3) << 6))
#define QCOM_SCM_ARGS5(a, b, c, d, e) \
	(5 | (((a) & 3) << 4) | (((b) & 3) << 6) | (((c) & 3) << 8) | \
	 (((d) & 3) << 10) | (((e) & 3) << 12))
#define QSCM_VAL 0
#define QSCM_RW  2

/* ---- ION dmabuf backed by qcom_tzmem ---- */
struct tb_ion_buf {
	struct qcom_tzmem_pool *pool;
	void *vaddr;
	phys_addr_t paddr;
	size_t size;
};

struct tb_ion_attach {
	struct sg_table sgt;
};

static int tb_ion_attach_op(struct dma_buf *dmabuf,
			    struct dma_buf_attachment *attach)
{
	struct tb_ion_buf *buf = dmabuf->priv;
	struct tb_ion_attach *priv;
	int ret;

	priv = kzalloc(sizeof(*priv), GFP_KERNEL);
	if (!priv)
		return -ENOMEM;

	ret = sg_alloc_table(&priv->sgt, 1, GFP_KERNEL);
	if (ret) {
		kfree(priv);
		return ret;
	}

	sg_set_page(priv->sgt.sgl, phys_to_page(buf->paddr), buf->size,
		    offset_in_page(buf->paddr));
	sg_dma_address(priv->sgt.sgl) = buf->paddr;
	sg_dma_len(priv->sgt.sgl) = buf->size;
	attach->priv = priv;
	return 0;
}

static void tb_ion_detach_op(struct dma_buf *dmabuf,
			     struct dma_buf_attachment *attach)
{
	struct tb_ion_attach *priv = attach->priv;

	if (priv) {
		sg_free_table(&priv->sgt);
		kfree(priv);
	}
}

static struct sg_table *tb_ion_map_dma_buf(struct dma_buf_attachment *attach,
					    enum dma_data_direction dir)
{
	struct tb_ion_attach *priv = attach->priv;
	return &priv->sgt;
}

static void tb_ion_unmap_dma_buf(struct dma_buf_attachment *attach,
				 struct sg_table *sgt,
				 enum dma_data_direction dir)
{
}

static int tb_ion_mmap(struct dma_buf *dmabuf, struct vm_area_struct *vma)
{
	struct tb_ion_buf *buf = dmabuf->priv;
	unsigned long size = vma->vm_end - vma->vm_start;
	unsigned long offset = vma->vm_pgoff << PAGE_SHIFT;

	if (offset > buf->size || size > buf->size - offset)
		return -EINVAL;

	/* qcom_tzmem uses dma_alloc_coherent on non-coherent scm device (Normal-NC) */
	vma->vm_page_prot = pgprot_writecombine(vma->vm_page_prot);
	return remap_pfn_range(vma, vma->vm_start,
			       (buf->paddr + offset) >> PAGE_SHIFT,
			       size, vma->vm_page_prot);
}

static int tb_ion_begin_cpu(struct dma_buf *dmabuf, enum dma_data_direction dir)
{
	mb();
	return 0;
}

static int tb_ion_end_cpu(struct dma_buf *dmabuf, enum dma_data_direction dir)
{
	mb();
	return 0;
}

static void tb_ion_release(struct dma_buf *dmabuf)
{
	struct tb_ion_buf *buf = dmabuf->priv;

	if (!buf)
		return;
	if (buf->vaddr)
		qcom_tzmem_free(buf->vaddr);
	if (buf->pool)
		qcom_tzmem_pool_free(buf->pool);
	kfree(buf);
}

static const struct dma_buf_ops tb_ion_dmabuf_ops = {
	.attach = tb_ion_attach_op,
	.detach = tb_ion_detach_op,
	.map_dma_buf = tb_ion_map_dma_buf,
	.unmap_dma_buf = tb_ion_unmap_dma_buf,
	.mmap = tb_ion_mmap,
	.begin_cpu_access = tb_ion_begin_cpu,
	.end_cpu_access = tb_ion_end_cpu,
	.release = tb_ion_release,
};

static long tb_ion_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	struct tb_ion_allocation_data data;
	struct qcom_tzmem_pool_config pcfg = {};
	struct tb_ion_buf *buf;
	DEFINE_DMA_BUF_EXPORT_INFO(exp_info);
	struct dma_buf *dmabuf;
	size_t aligned;
	int fd;

	if (cmd == TB_ION_IOC_HEAP_QUERY) {
		struct tb_ion_heap_query query;

		if (copy_from_user(&query, (void __user *)arg, sizeof(query)))
			return -EFAULT;
		/*
		 * /dev/ion is only a QSEECOM TZ-memory shim; report 0 generic
		 * ION heaps so libdmabufheap (minigbm) satisfies its non-legacy
		 * ION query check without aborting and keeps using /dev/dma_heap.
		 */
		query.cnt = 0;
		if (copy_to_user((void __user *)arg, &query, sizeof(query)))
			return -EFAULT;
		return 0;
	}

	if (cmd != TB_ION_IOC_ALLOC)
		return -ENOTTY;

	if (copy_from_user(&data, (void __user *)arg, sizeof(data)))
		return -EFAULT;

	/*
	 * /dev/ion is strictly a QSEECOM TZ-memory shim (ION_QSECOM_HEAP_ID=27,
	 * ION_QSECOM_TA_HEAP_ID=19). Reject generic system heap allocations so
	 * MediaCodec/C2AllocatorIon falls back to /dev/dma_heap/system instead
	 * of handing XPU-protected tzmem to non-secure DMA engines like Venus.
	 */
	if (!(data.heap_id_mask & ((1U << 27) | (1U << 19))))
		return -ENODEV;

	if (!data.len || data.len > 24 * SZ_1M)
		return -EINVAL;

	aligned = ALIGN((size_t)data.len, SZ_256K);
	if (aligned > 24 * SZ_1M)
		aligned = PAGE_ALIGN((size_t)data.len);
	buf = kzalloc(sizeof(*buf), GFP_KERNEL);
	if (!buf)
		return -ENOMEM;

	pcfg.initial_size = aligned;
	pcfg.policy = QCOM_TZMEM_POLICY_STATIC;
	pcfg.max_size = aligned;
	buf->pool = qcom_tzmem_pool_new(&pcfg);
	if (IS_ERR(buf->pool)) {
		int err = PTR_ERR(buf->pool);

		pr_err("tb_ion: qcom_tzmem_pool_new(%zu) failed: %d\n", aligned, err);
		kfree(buf);
		return err;
	}

	buf->vaddr = qcom_tzmem_alloc(buf->pool, aligned, GFP_KERNEL);
	if (!buf->vaddr) {
		pr_err("tb_ion: qcom_tzmem_alloc(%zu) failed\n", aligned);
		qcom_tzmem_pool_free(buf->pool);
		kfree(buf);
		return -ENOMEM;
	}
	buf->paddr = qcom_tzmem_to_phys(buf->vaddr);
	buf->size = aligned;
	memset(buf->vaddr, 0, aligned);

	exp_info.ops = &tb_ion_dmabuf_ops;
	exp_info.size = aligned;
	exp_info.flags = O_RDWR | O_CLOEXEC;
	exp_info.priv = buf;

	dmabuf = dma_buf_export(&exp_info);
	if (IS_ERR(dmabuf)) {
		int err = PTR_ERR(dmabuf);

		qcom_tzmem_free(buf->vaddr);
		qcom_tzmem_pool_free(buf->pool);
		kfree(buf);
		return err;
	}

	fd = dma_buf_fd(dmabuf, O_CLOEXEC);
	if (fd < 0) {
		dma_buf_put(dmabuf);
		return fd;
	}

	data.fd = fd;
	if (copy_to_user((void __user *)arg, &data, sizeof(data))) {
		/* fd already installed in fdtable; userspace can close or process exit cleans */
		return -EFAULT;
	}

	pr_debug("tb_ion: alloc len=%zu paddr=%pa fd=%d\n", aligned, &buf->paddr, fd);
	return 0;
}

static const struct file_operations tb_ion_fops = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = tb_ion_ioctl,
	.compat_ioctl = tb_ion_ioctl,
};

static struct miscdevice tb_ion_misc = {
	.minor = MISC_DYNAMIC_MINOR,
	.name = "ion",
	.fops = &tb_ion_fops,
	.mode = 0666,
};

/* ---- QSEECOM state & helpers ---- */
struct tb_qseecom_app_entry {
	struct list_head list;
	char app_name[TB_MAX_APP_NAME_SIZE];
	u32 app_id;
	u32 app_arch;
	u32 ref_cnt;
};

struct tb_qseecom_listener_entry {
	struct list_head list;
	u32 listener_id;
	struct dma_buf *dmabuf;
	struct tb_ion_buf *ibuf;
	u64 user_sb_base;
	u32 sb_len;
	wait_queue_head_t rcv_wq;
	wait_queue_head_t rsp_wq;
	int rcv_flag;
	int rsp_flag;
	int abort;
};

enum tb_qseecom_handle_type {
	TB_QSEECOM_NONE = 0,
	TB_QSEECOM_CLIENT,
	TB_QSEECOM_LISTENER,
};

struct tb_qseecom_client {
	enum tb_qseecom_handle_type type;
	struct mutex lock;
	/* client app */
	char app_name[TB_MAX_APP_NAME_SIZE];
	u32 app_id;
	u32 app_arch;
	struct dma_buf *sb_dmabuf;
	struct tb_ion_buf *sb_ibuf;
	u64 user_sb_base;
	u32 sb_len;
	/* listener */
	u32 listener_id;
};

static DEFINE_MUTEX(tb_apps_lock);
static LIST_HEAD(tb_apps_list);

static DEFINE_MUTEX(tb_lstnr_lock);
static LIST_HEAD(tb_lstnr_list);

static DEFINE_MUTEX(tb_app_access_lock);

static int tb_get_ion_dmabuf(int fd, struct dma_buf **out_db, struct tb_ion_buf **out_ib)
{
	struct dma_buf *db = dma_buf_get(fd);

	if (IS_ERR(db))
		return PTR_ERR(db);
	if (db->ops != &tb_ion_dmabuf_ops) {
		dma_buf_put(db);
		return -EINVAL;
	}
	*out_db = db;
	*out_ib = db->priv;
	return 0;
}

static struct tb_qseecom_listener_entry *tb_find_listener_locked(u32 id)
{
	struct tb_qseecom_listener_entry *e;

	list_for_each_entry(e, &tb_lstnr_list, list) {
		if (e->listener_id == id)
			return e;
	}
	return NULL;
}

static int tb_handle_incomplete_or_blocked(u32 app_id, u64 *result, u64 *resp_type, u64 *data)
{
	int round = 0;

	while (*result == QSEOS_RESULT_INCOMPLETE ||
	       *result == QSEOS_RESULT_BLOCKED_ON_LSTNR) {
		u32 lstnr_id = (u32)(*data);
		struct tb_qseecom_listener_entry *le;
		u64 args[2];
		u32 *sb32 = NULL;
		int rc;

		round++;
		if (app_id == 1 || lstnr_id == 0x2000 || round <= 2)
			pr_info("tb_qseecom: app_id=%u round=%d res=0x%llx type=0x%llx data=0x%llx\n",
				app_id, round, *result, *resp_type, *data);

		if (*result == QSEOS_RESULT_BLOCKED_ON_LSTNR) {
			u64 carg = *resp_type ? *resp_type : *data;

			msleep(10);
			rc = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
						       7 /* TZ_CMD_LSTNR_CONT_SMCINVOKE */,
						       QCOM_SCM_ARGS1(QSCM_VAL),
						       &carg, 1,
						       result, resp_type, data);
			if (rc) {
				carg = *data;
				rc = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
							       TZ_CMD_LSTNR_CONT,
							       QCOM_SCM_ARGS1(QSCM_VAL),
							       &carg, 1,
							       result, resp_type, data);
			}
			if (rc)
				return rc;
			continue;
		}

		mutex_lock(&tb_lstnr_lock);
		le = tb_find_listener_locked(lstnr_id);
		if (!le || le->abort) {
			mutex_unlock(&tb_lstnr_lock);
			pr_err("tb_qseecom: missing listener_id=0x%x (%u) while app_id=%u blocked\n",
			       lstnr_id, lstnr_id, app_id);
			args[0] = lstnr_id;
			args[1] = QSEOS_RESULT_FAILURE;
			qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
						  TZ_CMD_LSTNR_RSP,
						  QCOM_SCM_ARGS2(QSCM_VAL, QSCM_VAL),
						  args, 2, result, resp_type, data);
			return -ENODEV;
		}
		sb32 = (u32 *)le->ibuf->vaddr;
		if (app_id == 1 || lstnr_id == 0x2000)
			pr_info("tb_qseecom: lstnr=0x%x REQ sb=%08x,%08x,%08x,%08x\n",
				lstnr_id, sb32[0], sb32[1], sb32[2], sb32[3]);
		le->rcv_flag = 1;
		wake_up_interruptible(&le->rcv_wq);
		mutex_unlock(&tb_lstnr_lock);

		rc = wait_event_interruptible(le->rsp_wq, le->rsp_flag || le->abort);
		if (rc || le->abort) {
			pr_err("tb_qseecom: lstnr=0x%x wait aborted rc=%d abort=%d -> sending FAILURE\n",
			       lstnr_id, rc, le->abort);
			args[0] = lstnr_id;
			args[1] = QSEOS_RESULT_FAILURE;
			qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
						  TZ_CMD_LSTNR_RSP,
						  QCOM_SCM_ARGS2(QSCM_VAL, QSCM_VAL),
						  args, 2, result, resp_type, data);
			return rc ? rc : -ENODEV;
		}

		mutex_lock(&tb_lstnr_lock);
		le->rsp_flag = 0;
		if (app_id == 1 || lstnr_id == 0x2000)
			pr_info("tb_qseecom: lstnr=0x%x RSP sb=%08x,%08x,%08x,%08x\n",
				lstnr_id, sb32[0], sb32[1], sb32[2], sb32[3]);
		mutex_unlock(&tb_lstnr_lock);

		dsb(sy);
		args[0] = lstnr_id;
		args[1] = QSEOS_RESULT_SUCCESS;
		rc = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
					       TZ_CMD_LSTNR_RSP,
					       QCOM_SCM_ARGS2(QSCM_VAL, QSCM_VAL),
					       args, 2, result, resp_type, data);
		if (app_id == 1 || lstnr_id == 0x2000 || rc)
			pr_info("tb_qseecom: lstnr=0x%x RSP_SCM rc=%d res=0x%llx type=0x%llx data=0x%llx\n",
				lstnr_id, rc, *result, *resp_type, *data);
		if (rc)
			return rc;
	}
	return 0;
}

static long tb_ioctl_load_app(struct tb_qseecom_client *cl, void __user *argp,
			      bool is_serv_img)
{
	struct tb_qseecom_load_img_req req;
	struct tb_qseecom_app_entry *entry;
	struct dma_buf *db = NULL;
	struct tb_ion_buf *ib = NULL;
	void *tmp_va = NULL;
	dma_addr_t tmp_pa = 0;
	u32 existing_id = 0;
	u32 cmd_id = is_serv_img ? TZ_CMD_LOAD_SERV_IMAGE : TZ_CMD_APP_START;
	int ret;

	if (copy_from_user(&req, argp, sizeof(req)))
		return -EFAULT;

	req.img_name[TB_MAX_APP_NAME_SIZE - 1] = '\0';

	if (!is_serv_img) {
		ret = qcom_scm_qseecom_app_get_id(req.img_name, &existing_id);
		if (ret == 0) {
			mutex_lock(&tb_apps_lock);
			list_for_each_entry(entry, &tb_apps_list, list) {
				if (entry->app_id == existing_id) {
					entry->ref_cnt++;
					break;
				}
			}
			mutex_unlock(&tb_apps_lock);
			req.app_id = existing_id;
			cl->app_id = existing_id;
			cl->app_arch = req.app_arch;
			strscpy(cl->app_name, req.img_name, sizeof(cl->app_name));
			if (copy_to_user(argp, &req, sizeof(req)))
				return -EFAULT;
			return 0;
		}
	}

	if (req.ifd_data_fd < 0)
		return -EINVAL;

	ret = tb_get_ion_dmabuf(req.ifd_data_fd, &db, &ib);
	if (ret) {
		pr_err("tb_qseecom: load_%s(%s) bad ion fd %d: %d\n",
		       is_serv_img ? "serv" : "app", req.img_name, req.ifd_data_fd, ret);
		return ret;
	}

	if (!req.mdt_len || !req.img_len || req.mdt_len > ib->size || req.img_len > ib->size) {
		pr_err("tb_qseecom: load_%s(%s) bad lens mdt=%u img=%u buf=%zu\n",
		       is_serv_img ? "serv" : "app", req.img_name, req.mdt_len, req.img_len, ib->size);
		dma_buf_put(db);
		return -EINVAL;
	}

	if (is_serv_img) {
		tmp_va = qcom_scm_qseecom_alloc_dma(req.img_len, &tmp_pa);
		if (!tmp_va) {
			pr_err("tb_qseecom: alloc_dma(%u) failed for '%s'\n", req.img_len, req.img_name);
			dma_buf_put(db);
			return -ENOMEM;
		}
		memcpy(tmp_va, ib->vaddr, req.img_len);
		wmb();
		dma_buf_put(db);
		db = NULL;
		ib = NULL;
	} else {
		const u8 *hdr = (const u8 *)ib->vaddr;

		tmp_pa = ib->paddr;
		mb();
		pr_info("tb_qseecom: app '%s' ion_hdr=%02x%02x%02x%02x ib_sz=%zu\n",
			req.img_name, hdr[0], hdr[1], hdr[2], hdr[3], ib->size);
	}

	{
		u64 args[3] = { req.mdt_len, req.img_len, (u64)tmp_pa };
		u64 result = 0, resp_type = 0, data = 0;

		pr_info("tb_qseecom: loading %s '%s' mdt=%u img=%u pa=%pad (%s)\n",
			is_serv_img ? "serv" : "app", req.img_name,
			req.mdt_len, req.img_len, &tmp_pa,
			is_serv_img ? "dma" : "tzmem");

		ret = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_APP_MGR,
						cmd_id,
						QCOM_SCM_ARGS3(QSCM_VAL, QSCM_VAL, QSCM_VAL),
						args, 3, &result, &resp_type, &data);
		if (ret) {
			pr_err("tb_qseecom: %s SCM failed for '%s': %d\n",
			       is_serv_img ? "LOAD_SERV" : "APP_START", req.img_name, ret);
			if (is_serv_img)
				qcom_scm_qseecom_free_dma(req.img_len, tmp_va, tmp_pa);
			else if (db)
				dma_buf_put(db);
			return ret;
		}

		if (result == QSEOS_RESULT_INCOMPLETE ||
		    result == QSEOS_RESULT_BLOCKED_ON_LSTNR) {
			ret = tb_handle_incomplete_or_blocked((u32)data, &result,
							      &resp_type, &data);
			if (ret) {
				if (is_serv_img)
					qcom_scm_qseecom_free_dma(req.img_len, tmp_va, tmp_pa);
				else if (db)
					dma_buf_put(db);
				return ret;
			}
		}

		if (is_serv_img)
			qcom_scm_qseecom_free_dma(req.img_len, tmp_va, tmp_pa);
		else if (db)
			dma_buf_put(db);

		if (result != QSEOS_RESULT_SUCCESS) {
			pr_err("tb_qseecom: TZ rejected '%s': result=0x%llx type=0x%llx data=0x%llx\n",
			       req.img_name, result, resp_type, data);
			return -EFAULT;
		}

		if (is_serv_img) {
			pr_info("tb_qseecom: loaded service image '%s'\n", req.img_name);
			if (copy_to_user(argp, &req, sizeof(req)))
				return -EFAULT;
			return 0;
		}

		req.app_id = (u32)data;
		if (!req.app_id)
			qcom_scm_qseecom_app_get_id(req.img_name, &req.app_id);
	}

	entry = kzalloc(sizeof(*entry), GFP_KERNEL);
	if (entry) {
		strscpy(entry->app_name, req.img_name, sizeof(entry->app_name));
		entry->app_id = req.app_id;
		entry->app_arch = req.app_arch;
		entry->ref_cnt = 1;
		mutex_lock(&tb_apps_lock);
		list_add_tail(&entry->list, &tb_apps_list);
		mutex_unlock(&tb_apps_lock);
	}

	cl->type = TB_QSEECOM_CLIENT;
	cl->app_id = req.app_id;
	cl->app_arch = req.app_arch;
	strscpy(cl->app_name, req.img_name, sizeof(cl->app_name));

	pr_info("tb_qseecom: loaded app '%s' app_id=%u arch=%u\n",
		cl->app_name, cl->app_id, cl->app_arch);

	if (copy_to_user(argp, &req, sizeof(req)))
		return -EFAULT;
	return 0;
}

static long tb_ioctl_query_app(struct tb_qseecom_client *cl, void __user *argp)
{
	struct tb_qseecom_qseos_app_load_query q;
	u32 app_id = 0;
	int ret;

	if (copy_from_user(&q, argp, sizeof(q)))
		return -EFAULT;
	q.app_name[TB_MAX_APP_NAME_SIZE - 1] = '\0';

	ret = qcom_scm_qseecom_app_get_id(q.app_name, &app_id);
	if (ret == -ENOENT)
		return 0;
	if (ret)
		return ret;

	q.app_id = app_id;
	q.app_arch = 2; /* ELFCLASS64 */
	mutex_lock(&tb_apps_lock);
	{
		struct tb_qseecom_app_entry *e;

		list_for_each_entry(e, &tb_apps_list, list) {
			if (e->app_id == app_id) {
				q.app_arch = e->app_arch ? e->app_arch : 2;
				e->ref_cnt++;
				break;
			}
		}
	}
	mutex_unlock(&tb_apps_lock);

	cl->app_id = app_id;
	cl->app_arch = q.app_arch;
	strscpy(cl->app_name, q.app_name, sizeof(cl->app_name));

	if (copy_to_user(argp, &q, sizeof(q)))
		return -EFAULT;
	return -EEXIST;
}

static long tb_ioctl_set_mem_param(struct tb_qseecom_client *cl, void __user *argp)
{
	struct tb_qseecom_set_sb_mem_param_req req;
	struct dma_buf *db = NULL;
	struct tb_ion_buf *ib = NULL;
	int ret;

	if (copy_from_user(&req, argp, sizeof(req)))
		return -EFAULT;

	if (!req.sb_len || !req.virt_sb_base)
		return -EINVAL;

	ret = tb_get_ion_dmabuf(req.ifd_data_fd, &db, &ib);
	if (ret)
		return ret;

	if (req.sb_len > ib->size) {
		dma_buf_put(db);
		return -EINVAL;
	}

	if (cl->sb_dmabuf)
		dma_buf_put(cl->sb_dmabuf);

	cl->sb_dmabuf = db;
	cl->sb_ibuf = ib;
	cl->user_sb_base = req.virt_sb_base;
	cl->sb_len = req.sb_len;
	return 0;
}

static int tb_send_app_cmd_scm(u32 app_id, u64 req_pa, u32 req_len,
			       u64 rsp_pa, u32 rsp_len)
{
	u64 args[5] = { app_id, req_pa, req_len, rsp_pa, rsp_len };
	u64 result = 0, resp_type = 0, data = 0;
	int ret;

	mutex_lock(&tb_app_access_lock);
	mb();
	ret = qcom_scm_qseecom_raw_call(TZ_OWNER_TZ_APPS, TZ_SVC_APP_ID_PLACEHOLDER,
					TZ_CMD_QSAPP_SEND_DATA,
					QCOM_SCM_ARGS5(QSCM_VAL, QSCM_RW, QSCM_VAL,
						       QSCM_RW, QSCM_VAL),
					args, 5, &result, &resp_type, &data);
	mb();
	if (ret) {
		mutex_unlock(&tb_app_access_lock);
		return ret;
	}

	if (result == QSEOS_RESULT_INCOMPLETE ||
	    result == QSEOS_RESULT_BLOCKED_ON_LSTNR) {
		ret = tb_handle_incomplete_or_blocked(app_id, &result,
						      &resp_type, &data);
		if (ret) {
			mutex_unlock(&tb_app_access_lock);
			return ret;
		}
	}

	mb();
	mutex_unlock(&tb_app_access_lock);
	if (result != QSEOS_RESULT_SUCCESS) {
		pr_err("tb_qseecom: app_id=%u SEND_DATA failed result=0x%llx type=0x%llx data=0x%llx\n",
		       app_id, result, resp_type, data);
		return -EIO;
	}
	return 0;
}

static long tb_ioctl_send_cmd(struct tb_qseecom_client *cl, void __user *argp,
			      bool modfd, bool is_64bit)
{
	struct tb_qseecom_send_modfd_cmd_req mreq = {};
	struct dma_buf *dbs[TB_MAX_ION_FD] = {};
	struct tb_ion_buf *ibs[TB_MAX_ION_FD] = {};
	u64 req_off, rsp_off;
	size_t psz = is_64bit ? sizeof(u64) : sizeof(u32);
	int i, ret;

	if (!cl->sb_ibuf || !cl->app_id)
		return -EINVAL;

	if (modfd) {
		if (copy_from_user(&mreq, argp, sizeof(mreq)))
			return -EFAULT;
	} else {
		struct tb_qseecom_send_cmd_req sreq;

		if (copy_from_user(&sreq, argp, sizeof(sreq)))
			return -EFAULT;
		mreq.cmd_req_buf = sreq.cmd_req_buf;
		mreq.cmd_req_len = sreq.cmd_req_len;
		mreq.resp_buf = sreq.resp_buf;
		mreq.resp_len = sreq.resp_len;
	}

	if (!mreq.cmd_req_len || !mreq.resp_len ||
	    mreq.cmd_req_buf < cl->user_sb_base ||
	    mreq.resp_buf < cl->user_sb_base)
		return -EINVAL;

	req_off = mreq.cmd_req_buf - cl->user_sb_base;
	rsp_off = mreq.resp_buf - cl->user_sb_base;
	if (req_off > cl->sb_len || mreq.cmd_req_len > cl->sb_len - req_off ||
	    rsp_off > cl->sb_len || mreq.resp_len > cl->sb_len - rsp_off)
		return -EINVAL;

	if (modfd) {
		for (i = 0; i < TB_MAX_ION_FD; i++) {
			u32 off;
			void *dst;

			if (mreq.ifd_data[i].fd <= 0)
				continue;
			off = mreq.ifd_data[i].cmd_buf_offset;
			if (off > mreq.cmd_req_len || psz > mreq.cmd_req_len - off) {
				ret = -EINVAL;
				goto out_put;
			}
			ret = tb_get_ion_dmabuf(mreq.ifd_data[i].fd, &dbs[i], &ibs[i]);
			if (ret)
				goto out_put;
			dst = (u8 *)cl->sb_ibuf->vaddr + req_off + off;
			if (is_64bit) {
				u64 pa = (u64)ibs[i]->paddr;

				memcpy(dst, &pa, sizeof(pa));
			} else {
				u32 pa32 = (u32)ibs[i]->paddr;

				if (ibs[i]->paddr > U32_MAX - ibs[i]->size) {
					pr_err("tb_qseecom: 32-bit PA overflow %pa\n",
					       &ibs[i]->paddr);
					ret = -EFAULT;
					goto out_put;
				}
				memcpy(dst, &pa32, sizeof(pa32));
			}
		}
	}

	ret = tb_send_app_cmd_scm(cl->app_id,
				  cl->sb_ibuf->paddr + req_off, mreq.cmd_req_len,
				  cl->sb_ibuf->paddr + rsp_off, mreq.resp_len);

	{
		static int trace_cnt;

		if (trace_cnt < 20) {
			u32 *rq = (u32 *)((u8 *)cl->sb_ibuf->vaddr + req_off);
			u32 *rs = (u32 *)((u8 *)cl->sb_ibuf->vaddr + rsp_off);

			trace_cnt++;
			pr_info("tb_qseecom: send[%d] app='%s'(%u) mod=%d 64=%d rlen=%u/%u rc=%d rq=%08x,%08x rs=%08x,%08x\n",
				trace_cnt, cl->app_name, cl->app_id, modfd, is_64bit,
				mreq.cmd_req_len, mreq.resp_len, ret,
				mreq.cmd_req_len >= 4 ? rq[0] : 0,
				mreq.cmd_req_len >= 8 ? rq[1] : 0,
				mreq.resp_len >= 4 ? rs[0] : 0,
				mreq.resp_len >= 8 ? rs[1] : 0);
		}
	}

	if (modfd) {
		for (i = 0; i < TB_MAX_ION_FD; i++) {
			if (dbs[i]) {
				void *dst = (u8 *)cl->sb_ibuf->vaddr + req_off +
					    mreq.ifd_data[i].cmd_buf_offset;
				memset(dst, 0, psz);
			}
		}
	}

out_put:
	for (i = 0; i < TB_MAX_ION_FD; i++) {
		if (dbs[i])
			dma_buf_put(dbs[i]);
	}
	return ret;
}

static int tb_unload_client_app(struct tb_qseecom_client *cl)
{
	struct tb_qseecom_app_entry *e, *tmp;
	bool do_scm_unload = false;

	if (!cl->app_id)
		return 0;

	if (!strncmp(cl->app_name, "keymaste", 8))
		goto put_sb;

	mutex_lock(&tb_apps_lock);
	list_for_each_entry_safe(e, tmp, &tb_apps_list, list) {
		if (e->app_id == cl->app_id) {
			if (e->ref_cnt > 0)
				e->ref_cnt--;
			if (e->ref_cnt == 0) {
				list_del(&e->list);
				kfree(e);
				do_scm_unload = true;
			}
			break;
		}
	}
	mutex_unlock(&tb_apps_lock);

	if (do_scm_unload) {
		u64 args[1] = { cl->app_id };
		u64 result = 0, resp_type = 0, data = 0;

		qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_APP_MGR,
					  TZ_CMD_APP_SHUTDOWN,
					  QCOM_SCM_ARGS1(QSCM_VAL),
					  args, 1, &result, &resp_type, &data);
	}

put_sb:
	cl->app_id = 0;
	if (cl->sb_dmabuf) {
		dma_buf_put(cl->sb_dmabuf);
		cl->sb_dmabuf = NULL;
		cl->sb_ibuf = NULL;
	}
	return 0;
}

static long tb_ioctl_register_listener(struct tb_qseecom_client *cl, void __user *argp)
{
	struct tb_qseecom_register_listener_req req;
	struct tb_qseecom_listener_entry *le;
	struct dma_buf *db = NULL;
	struct tb_ion_buf *ib = NULL;
	u64 args[3], result = 0, resp_type = 0, data = 0;
	int ret;

	if (copy_from_user(&req, argp, sizeof(req)))
		return -EFAULT;

	ret = tb_get_ion_dmabuf(req.ifd_data_fd, &db, &ib);
	if (ret)
		return ret;
	if (!req.sb_size || req.sb_size > ib->size) {
		dma_buf_put(db);
		return -EINVAL;
	}

	mutex_lock(&tb_lstnr_lock);
	if (tb_find_listener_locked(req.listener_id)) {
		mutex_unlock(&tb_lstnr_lock);
		dma_buf_put(db);
		return -EBUSY;
	}
	le = kzalloc(sizeof(*le), GFP_KERNEL);
	if (!le) {
		mutex_unlock(&tb_lstnr_lock);
		dma_buf_put(db);
		return -ENOMEM;
	}
	le->listener_id = req.listener_id;
	le->dmabuf = db;
	le->ibuf = ib;
	le->user_sb_base = req.virt_sb_base;
	le->sb_len = req.sb_size;
	init_waitqueue_head(&le->rcv_wq);
	init_waitqueue_head(&le->rsp_wq);

	args[0] = req.listener_id;
	args[1] = ib->paddr;
	args[2] = ib->size;
	mb();
	ret = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
					6 /* TZ_OS_REGISTER_LISTENER_SMCINVOKE_ID */,
					QCOM_SCM_ARGS3(QSCM_VAL, QSCM_RW, QSCM_VAL),
					args, 3, &result, &resp_type, &data);
	if (!ret && result == QSEOS_RESULT_SUCCESS) {
		pr_info("tb_qseecom: registered listener_id=0x%x via cmd=6(RW) sb_pa=%pa sb_len=%u\n",
			req.listener_id, &ib->paddr, req.sb_size);
	}
	if (ret || result != QSEOS_RESULT_SUCCESS) {
		result = resp_type = data = 0;
		ret = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
						TZ_CMD_LSTNR_REG,
						QCOM_SCM_ARGS3(QSCM_VAL, QSCM_RW, QSCM_VAL),
						args, 3, &result, &resp_type, &data);
		if (!ret && result == QSEOS_RESULT_SUCCESS)
			pr_info("tb_qseecom: registered listener_id=0x%x via cmd=1(RW) sb_pa=%pa sb_len=%u\n",
				req.listener_id, &ib->paddr, req.sb_size);
	}
	if (ret || result != QSEOS_RESULT_SUCCESS) {
		result = resp_type = data = 0;
		ret = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
						6 /* TZ_OS_REGISTER_LISTENER_SMCINVOKE_ID */,
						QCOM_SCM_ARGS3(QSCM_VAL, QSCM_VAL, QSCM_VAL),
						args, 3, &result, &resp_type, &data);
		if (!ret && result == QSEOS_RESULT_SUCCESS)
			pr_info("tb_qseecom: registered listener_id=0x%x via cmd=6(VAL) sb_pa=%pa sb_len=%u\n",
				req.listener_id, &ib->paddr, req.sb_size);
	}
	if (ret || result != QSEOS_RESULT_SUCCESS) {
		result = resp_type = data = 0;
		ret = qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
						TZ_CMD_LSTNR_REG,
						QCOM_SCM_ARGS3(QSCM_VAL, QSCM_VAL, QSCM_VAL),
						args, 3, &result, &resp_type, &data);
		if (!ret && result == QSEOS_RESULT_SUCCESS)
			pr_info("tb_qseecom: registered listener_id=0x%x via cmd=1(VAL) sb_pa=%pa sb_len=%u\n",
				req.listener_id, &ib->paddr, req.sb_size);
	}
	if (ret || result != QSEOS_RESULT_SUCCESS) {
		mutex_unlock(&tb_lstnr_lock);
		kfree(le);
		dma_buf_put(db);
		return ret ? ret : -EIO;
	}

	list_add_tail(&le->list, &tb_lstnr_list);
	mutex_unlock(&tb_lstnr_lock);

	cl->type = TB_QSEECOM_LISTENER;
	cl->listener_id = req.listener_id;
	return 0;
}

static long tb_ioctl_unregister_listener(struct tb_qseecom_client *cl)
{
	struct tb_qseecom_listener_entry *le;
	u64 args[1], result = 0, resp_type = 0, data = 0;

	if (!cl->listener_id)
		return 0;

	mutex_lock(&tb_lstnr_lock);
	le = tb_find_listener_locked(cl->listener_id);
	if (le) {
		le->abort = 1;
		wake_up_all(&le->rcv_wq);
		wake_up_all(&le->rsp_wq);
		list_del(&le->list);
	}
	mutex_unlock(&tb_lstnr_lock);

	args[0] = cl->listener_id;
	qcom_scm_qseecom_raw_call(TZ_OWNER_QSEE_OS, TZ_SVC_LISTENER,
				  TZ_CMD_LSTNR_UNREG,
				  QCOM_SCM_ARGS1(QSCM_VAL),
				  args, 1, &result, &resp_type, &data);

	if (le) {
		dma_buf_put(le->dmabuf);
		kfree(le);
	}
	cl->listener_id = 0;
	return 0;
}

static int tb_qseecom_open(struct inode *inode, struct file *file)
{
	struct tb_qseecom_client *cl = kzalloc(sizeof(*cl), GFP_KERNEL);

	if (!cl)
		return -ENOMEM;
	mutex_init(&cl->lock);
	file->private_data = cl;
	return 0;
}

static int tb_qseecom_release(struct inode *inode, struct file *file)
{
	struct tb_qseecom_client *cl = file->private_data;

	if (!cl)
		return 0;
	if (cl->type == TB_QSEECOM_LISTENER && cl->listener_id)
		tb_ioctl_unregister_listener(cl);
	else
		tb_unload_client_app(cl);
	kfree(cl);
	return 0;
}

static long tb_qseecom_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	struct tb_qseecom_client *cl = file->private_data;
	void __user *argp = (void __user *)arg;

	switch (cmd) {
	case QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ: {
		struct tb_qseecom_qseos_version_req req = {};
		u32 raw_ver = 0;
		int ret = qcom_scm_qseecom_get_version(&raw_ver);

		if (ret)
			return ret;
		/*
		 * libQSEEComAPI.so expects the QSEECOM UAPI version (QSEOS_VERSION_14 = 0x14),
		 * NOT the raw TZ firmware version (e.g. 0x1000000). QSEECom_receive_req() only
		 * copies ion_sbuffer into caller stack buffers when handle->qseos_version == 0x14.
		 */
		req.qseos_version = 0x14;
		if (copy_to_user(argp, &req, sizeof(req)))
			return -EFAULT;
		return 0;
	}
	case QSEECOM_IOCTL_APP_LOADED_QUERY_REQ:
		return tb_ioctl_query_app(cl, argp);
	case QSEECOM_IOCTL_LOAD_APP_REQ:
		return tb_ioctl_load_app(cl, argp, false);
	case QSEECOM_IOCTL_LOAD_APP_V2_REQ:
		return tb_ioctl_load_app(cl, argp, true);
	case QSEECOM_IOCTL_SET_MEM_PARAM_REQ:
		return tb_ioctl_set_mem_param(cl, argp);
	case QSEECOM_IOCTL_SEND_CMD_REQ:
		return tb_ioctl_send_cmd(cl, argp, false, false);
	case QSEECOM_IOCTL_SEND_MODFD_CMD_REQ:
		return tb_ioctl_send_cmd(cl, argp, true, false);
	case QSEECOM_IOCTL_SEND_MODFD_CMD_64_REQ:
		return tb_ioctl_send_cmd(cl, argp, true, true);
	case QSEECOM_IOCTL_UNLOAD_APP_REQ:
		return tb_unload_client_app(cl);
	case QSEECOM_IOCTL_REGISTER_LISTENER_REQ:
		return tb_ioctl_register_listener(cl, argp);
	case QSEECOM_IOCTL_UNREGISTER_LISTENER_REQ:
		return tb_ioctl_unregister_listener(cl);
	case QSEECOM_IOCTL_RECEIVE_REQ: {
		struct tb_qseecom_listener_entry *le;
		int ret;

		mutex_lock(&tb_lstnr_lock);
		le = tb_find_listener_locked(cl->listener_id);
		mutex_unlock(&tb_lstnr_lock);
		if (!le)
			return -ENODATA;
		ret = wait_event_interruptible(le->rcv_wq, le->rcv_flag || le->abort);
		if (ret || le->abort)
			return ret ? ret : -ENODEV;
		mutex_lock(&tb_lstnr_lock);
		le->rcv_flag = 0;
		mutex_unlock(&tb_lstnr_lock);
		return 0;
	}
	case QSEECOM_IOCTL_SEND_RESP_REQ: {
		struct tb_qseecom_listener_entry *le;

		mutex_lock(&tb_lstnr_lock);
		le = tb_find_listener_locked(cl->listener_id);
		if (le) {
			le->rsp_flag = 1;
			wake_up_interruptible(&le->rsp_wq);
		}
		mutex_unlock(&tb_lstnr_lock);
		return le ? 0 : -EINVAL;
	}
	case QSEECOM_IOCTL_SEND_MODFD_RESP:
	case QSEECOM_IOCTL_SEND_MODFD_RESP_64: {
		struct tb_qseecom_listener_entry *le;

		mutex_lock(&tb_lstnr_lock);
		le = tb_find_listener_locked(cl->listener_id);
		if (le) {
			le->rsp_flag = 1;
			wake_up_interruptible(&le->rsp_wq);
		}
		mutex_unlock(&tb_lstnr_lock);
		return le ? 0 : -EINVAL;
	}
	default:
		pr_warn_ratelimited("tb_qseecom: unsupported ioctl 0x%x\n", cmd);
		return -ENOTTY;
	}
}

static const struct file_operations tb_qseecom_fops = {
	.owner = THIS_MODULE,
	.open = tb_qseecom_open,
	.release = tb_qseecom_release,
	.unlocked_ioctl = tb_qseecom_ioctl,
	.compat_ioctl = tb_qseecom_ioctl,
};

static struct miscdevice tb_qseecom_misc = {
	.minor = MISC_DYNAMIC_MINOR,
	.name = "qseecom",
	.fops = &tb_qseecom_fops,
	.mode = 0666,
};

static int __init tb371fc_qseecom_compat_init(void)
{
	u32 ver = 0;
	int ret;

	if (!qcom_scm_is_available())
		return -ENODEV;

	ret = qcom_scm_qseecom_get_version(&ver);
	if (ret) {
		pr_err("tb_qseecom: get_version failed: %d\n", ret);
		return ret;
	}

	ret = misc_register(&tb_ion_misc);
	if (ret) {
		pr_err("tb_qseecom: misc_register(ion) failed: %d\n", ret);
		return ret;
	}

	ret = misc_register(&tb_qseecom_misc);
	if (ret) {
		pr_err("tb_qseecom: misc_register(qseecom) failed: %d\n", ret);
		misc_deregister(&tb_ion_misc);
		return ret;
	}

	pr_info("tb_qseecom: ready (qsee_version=0x%x)\n", ver);
	return 0;
}

static void __exit tb371fc_qseecom_compat_exit(void)
{
	misc_deregister(&tb_qseecom_misc);
	misc_deregister(&tb_ion_misc);
}

module_init(tb371fc_qseecom_compat_init);
module_exit(tb371fc_qseecom_compat_exit);

MODULE_LICENSE("GPL");
MODULE_IMPORT_NS("DMA_BUF");
MODULE_DESCRIPTION("TB371FC QSEECOM + ION compatibility bridge");
