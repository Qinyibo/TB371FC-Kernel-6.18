# TB371FC 6.18.64 Դ�빹���� R108 recovery ����

���Ϊ `collab/twrp-pstore-readback@6fe9d123af0eb4bb1df08754155c3285dee4982f`��
v37 �����֤�ݸ��ǰ˺ˡ�USB CDC��UFS probe �ͷ���ö�١��º�ѡ��
TLMM���ڴ沼���� storage I/O ������ͬһ̨ spinel �ϵ���ʵ�⡣

## һ��׼�������ں�

�� WSL2 ��ԭ�� ext4 Ŀ¼�����������Ŀ¼����ָ�򱾻��浵��ο�����

| ���� | ���� |
| --- | --- |
| `linux_reference` | �Ѱ��� Linux Stable `fd7cfd39c88596fec816639ad83cbf3e9d316372` �Ĳο� Git Դ���� |
| `runtime_dtb`��`runtime_iomem` | v4 �ڴ�������õ�ͬ������ʱ FDT �� root �ɼ��� `/proc/iomem` �浵 |
| `r108_source` | v3 Դ�빹����¼���õĸɾ� `r108-src`����ֻ�����봦�� |
| `kb50_config` | ԭʼ R5 #50 ���ã�SHA256 `4dcaebca4ccca59c5172b4e6c573bea22ed5b039a1cb8eab0fa45ff39bc6bf52` |
| `backup` | ԭ�� TWRP `recovery_a` 100 MiB ���ݣ�SHA256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7` |
| `busybox`��`mkbootimg`��`kexec_sysroot` | ���� ARM64 æ�С�AOSP ��װ���߼� ARM64 kexec sysroot�����þɹ������İ汾�͹�ϣ |

```bash
# run_parent ���Ѵ��ڵ� ext4 Ŀ¼��������Ŀ¼�ɽű���ռ������
bash scripts/build-tb371fc-linux618-source.sh \
    "$linux_reference" "$runtime_dtb" "$runtime_iomem" "$run_parent/linux618"
bash scripts/build-tb371fc-r108-source.sh \
    "$r108_source" "$kb50_config" "$run_parent/r108"
bash scripts/pack-tb371fc-source-recovery.sh \
    "$run_parent/linux618" "$run_parent/r108" "$backup" "$busybox" \
    "$mkbootimg" "$kexec_sysroot" "$run_parent/recovery"
```

Linux 6.18 �� UFS �޸Ľ��� `lenovo,tb371fc` ѡ���ʼ�����λ��
���� `GPIO_ACTIVE_LOW`���������Ժ���ʱ����� DTS �̳� USB2/UFS
��Դ�� SoC �� TLMM wakeup ���жϣ����� GPIO 40�C43������ý��ʱ��
������������ڼ���ã�SPMI ���ж���ʱ���������ء�

�����ڴ�ͼ���� DTS include �����ں˹���ϵͳ�������� DTB��
��¼ԭʼ�����ϣ�Ϳ��÷�Χ�������ض��˶ԡ�R108 װ�ش���Ϊ
`[0xa4000000, 0xae200000)`����ڶ��׶����������� RAM ��Χ������
��Ҫ��������֤������ splash ɫ�飬����ʱ����ָ��
`TB371FC_ENTRY_MARKER=1`��4 KiB/48 λ���ùر� EFI��������־���� CDC��
simplefb �ڽ�ֻ֤���������ڣ��������� framebuffer ��ͼ�ֱ����ա�

R108 �Ӷ���Դ�븱����������������֤�� kexec CPU reset helper ������
�µĹ̼� fallback ��ֵ��������� FDT ���Թر�ԭ��װ������ CNSS
�ڵ㲢�ض��˶ԣ����� recovery DTBO������ Stage-1 ȷ�� CPU0�����Ź�
δ�󶨡�CNSS ���ú��غ�У��ͨ�������յ�һ�� `TB371FC-LINUX618`
��������ʱ����ͨ�������ں˹ػ�·����ת��

## ���ձ߽�

- ��ѡ��������Ϊ `tb371fc-source-recovery.img`�������ű���¼���á�
  ��ϣ��DTB ������Աȼ���λ���뷴��ࡣ��װ�����Σ�����������˶�
  boot v2 SHA-1��������Stage-1 �ں���ű���Stage-2 �ں�/DTB/initramfs��
- �׶� 1 �����֤�ȼ�Ϊ `BUILD_ONLY`������غ�����֤���� CDC��
  CPU0�C7��TLMM ������ LUN���ٶ���ȷ�����ݵĹ̶�������ֻ����У�顣
  ÿ��д��ǰ��������Ȩ�˶��豸��A �ۡ�`recovery_a` ��������˰���
- ����׸�Դ���ѡ���� TLMM ̽�⸽����λ���̶� Image��R108��RAM��
  UFS �� SPMI���ȱȽ�����֤�� `<0 180>` �� `<40 4>`���پ���
  �Ƿ񵥶����� `wakeup-parent` ����С���ŷ�Χ��
