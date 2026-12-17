// SPDX-License-Identifier: MIT
#include <err.h>
#include <fcntl.h>
#include <linux/fscrypt.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static struct fscrypt_policy_v2 get_policy(const char *path)
{
    struct fscrypt_get_policy_ex_arg info = { .policy_size = sizeof(info.policy) };
    int fd = open(path, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0)
        err(1, "%s: open", path);
    if (ioctl(fd, FS_IOC_GET_ENCRYPTION_POLICY_EX, &info) < 0)
        err(1, "%s: get encryption policy", path);
    close(fd);
    if (info.policy.version != FSCRYPT_POLICY_V2 ||
        info.policy_size != sizeof(info.policy.v2))
        errx(1, "%s: unexpected encryption policy version or size", path);
    struct fscrypt_policy_v2 policy = info.policy.v2;
    printf("%s version=%u contents=%u names=%u flags=0x%x\n",
           path, policy.version, policy.contents_encryption_mode,
           policy.filenames_encryption_mode, policy.flags);
    if (policy.contents_encryption_mode != FSCRYPT_MODE_AES_256_XTS ||
        policy.filenames_encryption_mode != FSCRYPT_MODE_AES_256_CTS)
        errx(1, "%s: unexpected algorithms", path);
    return policy;
}

int main(void)
{
    struct fscrypt_policy_v2 de = get_policy("/data/system_de/0");
    struct fscrypt_policy_v2 ce = get_policy("/data/system_ce/0");
    if (memcmp(de.master_key_identifier, ce.master_key_identifier,
               sizeof(de.master_key_identifier)) == 0)
        errx(1, "DE and CE unexpectedly share the same key identifier");
    puts("Distinct DE and CE v2 key identifiers");
    return 0;
}
