// SPDX-License-Identifier: GPL-2.0-only
/* Optional, boot-lifetime diagnostic companion to tb371fc_qseecom_compat. */
#include <linux/debugfs.h>
#include <linux/dma-mapping.h>
#include <linux/firmware/qcom/qcom_scm.h>
#include <linux/firmware/qcom/qcom_tzmem.h>
#include <linux/module.h>
#include <linux/seq_file.h>
#include <linux/sizes.h>
#include <linux/slab.h>
#include <linux/unaligned.h>

static void *ring;
static size_t ring_size;
static bool wide;
static bool ready;

static void report_line(struct seq_file *out, const char *line)
{
	const char *field;
	unsigned int n;
	int error;

	if (strstr(line, "[gf_algo]")) {
		field = strstr(line, "g_fpTemplateNum=");
		if (field && sscanf(field, "g_fpTemplateNum=%u", &n) == 1)
			seq_printf(out, "g_fpTemplateNum=%u\n", n);
		field = strstr(line, "fingerFeatureRecognition err status=0x");
		if (field && sscanf(field, "fingerFeatureRecognition err status=0x %x", &n) == 1)
			seq_printf(out, "recognition_status=0x%x\n", n);
		if (strstr(line, "no finger match"))
			seq_puts(out, "no_finger_match\n");
	}
	if (strstr(line, "[gf_security]")) {
		field = strstr(line, "qsee_rsa_decrypt failed with result=");
		if (field && sscanf(field, "qsee_rsa_decrypt failed with result=%d", &error) == 1)
			seq_printf(out, "rsa_decrypt_error=%d\n", error);
		if (strstr(line, "qsee_cipher_decrypt API failed"))
			seq_puts(out, "cipher_decrypt_failed\n");
	}
}

static int goodix_diag_show(struct seq_file *out, void *unused)
{
	size_t header = wide ? 8 : 4, capacity = ring_size - header;
	u8 *data = (u8 *)ring + header;
	u8 pos[8], after[8];
	u32 wrap, offset;
	char *copy, *line;
	size_t length;

	if (!smp_load_acquire(&ready))
		return -EAGAIN;
	memcpy(pos, ring, header);
	dma_rmb();
	wrap = wide ? get_unaligned_le32(pos) : get_unaligned_le16(pos);
	offset = wide ? get_unaligned_le32(pos + 4) : get_unaligned_le16(pos + 2);
	if (offset >= capacity)
		return -EIO;
	length = wrap ? capacity : offset;
	copy = kvmalloc(length + 1, GFP_KERNEL);
	if (!copy)
		return -ENOMEM;
	if (wrap) {
		memcpy(copy, data + offset, capacity - offset);
		memcpy(copy + capacity - offset, data, offset);
	} else {
		memcpy(copy, data, length);
	}
	dma_rmb();
	memcpy(after, ring, header);
	if (memcmp(pos, after, header)) {
		kvfree(copy);
		return -EAGAIN;
	}
	seq_printf(out, "wrap=%u offset=%u\n", wrap, offset);
	copy[length] = 0;
	line = copy;
	while (line < copy + length) {
		size_t len = strcspn(line, "\r\n");
		char *next = line + len + 1;

		if (line + len == copy + length)
			break;
		line[len] = 0;
		if (!wrap || line != copy)
			report_line(out, line);
		line = next;
	}
	kvfree(copy);
	return 0;
}
DEFINE_SHOW_ATTRIBUTE(goodix_diag);

static int __init goodix_diag_init(void)
{
	struct qcom_tzmem_pool_config config = { .policy = QCOM_TZMEM_POLICY_STATIC };
	struct qcom_tzmem_pool *pool;
	struct dentry *file;
	u64 args[2] = { 6 }, result = 0, major, minor;
	int ret;

	/* Qualcomm SCM INFO/GET_FEATURE_VERSION, diagnostic feature 6. */
	ret = qcom_scm_qseecom_raw_call(2, 6, 3, 1, args, 1, &result, NULL, NULL);
	if (ret)
		return ret;
	major = (result >> 22) & 0x3ff;
	minor = (result >> 12) & 0x3ff;
	wide = major == 9 && (minor == 2 || minor == 3 || minor == 4);
	ring_size = wide ? SZ_128K : SZ_32K;
	/* QSEE OS app manager QUERY_ENCR_LOG_FEATURE. */
	ret = qcom_scm_qseecom_raw_call(50, 1, 0xb, 0, NULL, 0, &result, NULL, NULL);
	if (ret == -EIO) {
		/* Legacy firmware can lack QUERY_ENCR_LOG_FEATURE. Confirm via
		 * SIP INFO/IS_CALL_AVAILABLE before using the legacy log ABI.
		 */
		u64 query_id = 0x3200010b, available = 0;
		int probe;

		probe = qcom_scm_qseecom_raw_call(2, 6, 1, 1, &query_id, 1,
						  &available, NULL, NULL);
		pr_info("goodix_diag: encrypted log query availability rc=%d value=%llu\n",
			probe, available);
		if (!probe && !available) {
			ret = 0;
			result = 0;
		}
	}
	if (ret || result) {
		pr_info("goodix_diag: encrypted log query rc=%d result=%llu\n", ret, result);
		return ret ?: -EOPNOTSUPP;
	}
	config.initial_size = config.max_size = ring_size;
	pool = qcom_tzmem_pool_new(&config);
	if (IS_ERR(pool))
		return PTR_ERR(pool);
	ring = qcom_tzmem_alloc(pool, ring_size, GFP_KERNEL);
	if (!ring) {
		ret = -ENOMEM;
		goto free_pool;
	}
	memset(ring, 0, ring_size);
	args[0] = qcom_tzmem_to_phys(ring);
	args[1] = ring_size;
	file = debugfs_create_file("tb371fc_goodix_diag", 0400, NULL, NULL, &goodix_diag_fops);
	if (IS_ERR(file)) {
		ret = PTR_ERR(file);
		goto free_ring;
	}
	dma_wmb();
	/* QSEE OS app manager REGISTER_LOG_BUF, RW buffer followed by length. */
	ret = qcom_scm_qseecom_raw_call(50, 1, 6, 0x22, args, 2, &result, NULL, NULL);
	pr_info("goodix_diag: diag=%llu.%llu register rc=%d result=%llu\n",
		major, minor, ret, result);
	if (!ret && !result) {
		smp_store_release(&ready, true);
		return 0;
	}
	debugfs_remove(file);
	ret = ret ?: -EIO;
free_ring:
	qcom_tzmem_free(ring);
free_pool:
	qcom_tzmem_pool_free(pool);
	return ret;
}

/* Firmware retains the registered buffer until reset. No module_exit. */
module_init(goodix_diag_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC Goodix template count and recognition status diagnostics");
