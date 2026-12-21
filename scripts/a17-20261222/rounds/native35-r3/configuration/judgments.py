"""Independent interpretation of the pinned board config, not a list of forced settings."""
import re
mapping={
'TOUCHSCREEN_NT36523_SPI':('nt36523_ts','外置触控模块，实机驱动 NVT-ts-spi。'),
'INPUT_TB371FC_CTN730':('tb371fc_ctn730','手写笔驱动已加载，配笔与笔尖功能仍需实测。'),
'INPUT_TB371FC_GOODIX_FP':('tb371fc_goodix_fp','已加载板级指纹驱动，不能代替系统录入验收。'),
'CHARGER_TB371FC_SMB1396':('tb371fc_smb1396_pps','已有泵控制和保护模块，现场 enable=N，按机主要求保留。'),
'CHARGER_TB371FC_PM8150B':('qcom_pmic_tcpm + tb371fc_charge_report','现由 TCPM 与受电状态上报分工，无法据名称判定完全等价。'),
'VIDEO_TB371FC_HI1339':('hi1339_raw','已有摄像头模块，未启动相机验证画面。'),
'VIDEO_TB371FC_S5K4H7':('s5k4h7','已有摄像头模块，未启动相机验证画面。'),
'VIDEO_TB371FC_GT9772':('tb371fc_gt9772','已有镜头马达驱动，未执行对焦。'),
'SND_SOC_TFA98XX':('snd_soc_tfa98xx','功放模块已加载，未播放声音。'),
'TB371FC_QSEECOM_COMPAT':('tb371fc_qseecom_compat','设备接口已有单独模块，功能范围需另核。'),
'DRM_PANEL_BOE_TV101WUM_NL6':('panel_boe_tv101wum_nl6','源码配置 m。此机绑定 Novatek，未见 BOE 模块装载。'),
'DRM_PANEL_NOVATEK_NT36523':('panel_novatek_nt36523','MIPI-DSI 实际绑定 Novatek，屏幕 2944×1840。'),
'BACKLIGHT_TB371FC_KTZ8866':('tb371fc_ktz8866','背光模块在机，当前源码重编的代码段与实装有差异。')}
rules={}
def put(names,category,mark,why):
 for key in names.split():
  assert key not in rules,key
  rules[key]=(category,mark,why)
put('QCOM_GDSC','电源域','保留现版','bool 不允许 m。SM_GCC_8250 选择 y，当前 USB 主域为 on。需同时看 COMMON_CLK_QCOM 的交付方式。')
put('HARDENED_USERCOPY','安全','优先验证','ACK GKI 启用。检查板级模块和用户态数据交换，回归相机、图形、USB 与内核告警。')
put('FORTIFY_SOURCE','安全','优先验证','ACK GKI 启用。全量编译与启动后核实边界检查，修正真正的代码问题。')
put('RANDOMIZE_BASE','安全','优先验证','ACK GKI 启用。实机具备种子属性，仍须验证启动链、地址布局和多次冷启动。')
put('DEVMEM','安全','优先验证','当前启用且有设备节点。先核实调试工具依赖，发布候选评估按分支关闭。')
put('SECURITY_SELINUX_DEVELOP','安全','已具备','本机已编入。运行模式取决于启动参数与策略，本机为宽容模式。')
put('DEFAULT_SECURITY_SELINUX DEFAULT_SECURITY_DAC LSM','安全','优先核对','默认列表缺 SELinux，启动参数 lsm 覆盖后当前为 capability,selinux。须连同启动参数、策略和权限验证。')
put('BPF_LSM','安全','条件采用','ACK GKI 有此项。需同时核实 BTF、启动时 LSM 顺序和实际策略需求。')
put('SECURITY_LANDLOCK SECURITY_YAMA SECURITY_LOADPIN SECURITY_SAFESETID','安全','条件采用','按威胁模型、策略和实际启动列表分别验证。编译进去不保证在启动时参与执行。')
put('BOOT_CONFIG','启动','条件采用','ACK GKI 启用。本机启动格式仍用命令行，未见 /proc/bootconfig。迁移前核实引导器是否传入。')
put('PM_USERSPACE_AUTOSLEEP','休眠','专项对照','源码 ACK GKI 启用。现树直接使用点为随机数与 WireGuard，未发现 Wi-Fi 或 USB 直接使用。')
put('PM_WAKELOCKS PM_WAKELOCKS_LIMIT PM_WAKELOCKS_GC','休眠','保留现版','既有规则要求 y、上限 0 与关闭回收。上限 0 指不设数量上限。先测电源服务和休眠，不能从差异直接推断掉线。')
put('ARM64_VA_BITS ARM64_VA_BITS_39 ARM64_VA_BITS_48 ARCH_MMAP_RND_BITS_MAX PGTABLE_LEVELS','内存布局','保留现版','48 位和 39 位虚拟地址影响页表层级与随机化范围。三版均 4 KiB 页。变更需验证映射、图形和厂商模块。')
put('NR_CPUS NUMA CPUMASK_OFFSTACK','CPU','专项对照','实机 possible 0–7，单 NUMA 节点。512 为编译上限。与 8 或 32 对照内存、模块 ABI、调度和待机。')
put('UCLAMP_TASK UCLAMP_TASK_GROUP UCLAMP_BUCKETS_COUNT','调度','保留现版','现机已启用任务与组级 UCLAMP，20 桶，前台和顶层应用有接口。保留 Android 调度基线。')
put('LRU_GEN LRU_GEN_ENABLED LRU_GEN_WALKS_MMU','内存','保留现版','已编入且实机 lru_gen/enabled 为 0x0003。不能把另一份 GKI 文件当作当前缺少多代 LRU 的依据。')
put('SCSI_UFS_CRYPTO QCOM_INLINE_CRYPTO_ENGINE','存储','条件采用','文件级加密已开。未见 qcom,ice 引用、专用时钟和内联队列。先核实硬件描述与驱动，禁止直接替换数据路径。')
put('DMABUF_HEAPS_CMA','图形与媒体','条件采用','现有 CMA 32 MiB，堆节点为 system 与 system-uncached。先找需要连续内存堆的真实分配失败并验证权限。')
put('NETFILTER_XT_TARGET_CT NF_CONNTRACK_FTP NF_CONNTRACK_PPTP NF_CT_PROTO_GRE NF_NAT_FTP NF_NAT_PPTP IP6_NF_MATCH_RPFILTER NET_SCH_INGRESS NET_CLS_BPF NETFILTER_XT_MATCH_TCPMSS NETFILTER_XT_MATCH_LIMIT NETFILTER_XT_MATCH_U32 NETFILTER_XT_MATCH_POLICY NETFILTER_XT_MATCH_STATE','网络共享','保留现版','当前 USB 共享在此组合上通过 DHCP、DNS 和 HTTPS。保留已有 netd 规则和流量控制，模块化须核装载时机。')
put('NET_ACT_BPF NET_CLS_U32 NET_SCH_HTB NET_EMATCH NET_EMATCH_U32 IP_NF_TARGET_MASQUERADE NETFILTER_XT_TARGET_MARK','网络能力','条件采用','先以 netd、热点、VPN 或流量控制的实际规则和失败信息定需求。编译开关与当前运行功能分别验证。')
put('NF_TABLES NF_TABLES_INET NF_TABLES_IPV4 NF_TABLES_IPV6 NF_TABLES_NETDEV NFT_CT NFT_NAT NFT_MASQ NFT_REJECT NFT_LOG NFT_COMPAT','网络能力','条件采用','核对是否有 nftables 规则消费者。不能用这一组替换已实测的 xtables 共享规则。')
put('PPP PPP_BSDCOMP PPP_DEFLATE PPP_MPPE','网络能力','按需启用','只有明确的 PPP 网络需求才纳入。与已测 USB 共享和无线调试没有直接证据关联。')
put('ARMV8_DEPRECATED CP15_BARRIER_EMULATION SETEND_EMULATION SWP_EMULATION','兼容性','按需启用','旧指令兼容选项。先核实兼容应用和指令异常，避免无依据地增加模拟路径。')
put('CGROUP_DEBUG','诊断','按需启用','调试接口，应以定位需要为准，未发现常规功能依赖。')
put('EXPERT','配置依赖','单独核对','会显示额外选项并改变默认值。检查设备内存接口、文件句柄和 IPC 等联动变化。')
put('RT_GROUP_SCHED','调度','专项对照','实时线程组预算可能改变音频和前台调度。先核查 cgroup 策略并验证实时任务。')
put('SYSVIPC FHANDLE SYSVIPC_COMPAT SYSVIPC_SYSCTL','兼容性','保留现版','分支关闭后会连带裁剪接口。先排查受影响的用户态服务和工具。')
put('HARDENED_USERCOPY_DEFAULT_ON RANDOMIZE_MODULE_REGION_FULL SECURITY_PATH ARCH_HAS_ZONE_DMA_SET HAVE_ARCH_KCSAN SCSI_UFS_VARIABLE_SG_ENTRY_SIZE DMABUF_HEAPS_CMA_LEGACY SLHC NFT_REJECT_INET NFT_REJECT_IPV4 NFT_REJECT_IPV6 STRICT_DEVMEM MEDIA_HIDE_ANCILLARY_SUBDRV NET_EMATCH_STACK PPPOE_HASH_BITS','配置依赖','跟随上游选项','这是上游配置或选择组带来的变化。对照单项结果与直接依赖，不能据此再加一条独立要求。')
put('DEBUG_INFO_REDUCED DEBUG_INFO_BTF KALLSYMS_ALL FUNCTION_TRACE_ARGS PROBE_EVENTS_BTF_ARGS KPROBES KPROBE_EVENTS KRETPROBES','调试与追踪','保留现版','当前 BTF 和探针配置有诊断与统计用途。6.18 候选的精简调试信息会改变可追踪能力。')
put('TRANSPARENT_HUGEPAGE_ALWAYS TRANSPARENT_HUGEPAGE_MADVISE','内存','保留现版','本机使用 madvise。默认 always 需单独对照前台尾延迟、回收与内存压力。')
put('ZRAM_BACKEND_FORCE_LZO ZRAM_BACKEND_LZ4 ZRAM_BACKEND_ZSTD LZ4_COMPRESS ZSTD_COMPRESS','内存','保留现版','实机 zram 当前使用 lz4，同时具备 zstd。保留启动脚本选择，避免切换默认压缩器。')
put('PCIE_BUS_DEFAULT','PCIe','专项对照','核对 PCIe 实际策略、链路恢复和无线唤醒。该项不能直接修复 USB 外设的速率协商。')
put('TYPEC_MUX_PS5169','USB 与外屏','保留现版','实机 9-0028 绑定 PS5169，已观测方向切换。三份候选归一后均关闭。')
put('TYPEC_TCPM TYPEC_QCOM_PMIC TYPEC_DP_ALTMODE USB_DWC3 USB_DWC3_DUAL_ROLE USB_DWC3_QCOM USB_ROLE_SWITCH USB_CONFIGFS_RNDIS USB_CONFIGFS_NCM PHY_QCOM_QMP_COMBO','USB 与外屏','保留现版','实际有消费者。对比 Kconfig 外还需核实装模块代码、连接关系和实协商速率。')
put('NET_KEY NET_KEY_MIGRATE XFRM_MIGRATE VSOCKETS','系统网络','保留现版','当前网络、隧道或虚拟套接字能力。变更前核对 VPN、netd 与 Android 进程的使用。')
put('ANDROID_USB_CONFIGFS_UEVENT ANDROID_USB_CONFIGFS_F_ACC USB_UAS','USB 与外屏','按需启用','USB 共享与 MTP 已通过。这些开关对应额外事件、配件或主机传输场景，不能代替物理高速链路。')
put('UHID NLS_UTF8 FUSE_BPF','系统接口','保留现版','本地板级清单有明确要求。涉及 HID、文件名或 FUSE，不能因别的配置未启用而删除。')
put('EXTRA_FIRMWARE EXTRA_FIRMWARE_DIR','固件','路径与顺序','9 项固件名称集合相同，路径和次序不同。核过内容哈希，构建时按各自路径放置。')
put('PANIC_TIMEOUT','故障恢复','保留现版','候选中有从 0 改为 5 秒的值，影响异常现场和复位策略。')
put('BLK_DEV_NBD','存储','按需启用','网络块设备当前为模块。没有证据说明需内建。')
put('CRYPTO_LIB_ARC4','配置依赖','跟随上游选项','随相关网络协议依赖改变，先判断网络消费者。')
put('HIBERNATION HIBERNATION_DEF_COMP HIBERNATION_COMP_LZO HIBERNATION_SNAPSHOT_DEV ARCH_HIBERNATION_HEADER HIBERNATE_CALLBACKS PM_STD_PARTITION','休眠','专项对照','磁盘休眠与当前 s2idle 分开。先查启动、关机和内存依赖，再评估是否裁剪。')
put('MODULE_SIG CFI INIT_ON_ALLOC_DEFAULT_ON SHADOW_CALL_STACK','安全','专项对照','属于发布加固，须验证工具链、签名流程、全量模块、启动与性能。')
put('ATH11K ATH11K_PCI MAC80211 CFG80211 PCIE_QCOM PM_SLEEP PCIE_PME','Wi-Fi 与休眠','保留现版','已编入或已装载，需另查 WoWLAN 策略与休眠唤醒。不能用编译状态替代长睡实测。')
platform='ARM_QCOM_CPUFREQ_NVMEM ARM_SMMU ARM_SMMU_QCOM CEC_CORE COMMON_CLK_QCOM DRM_DISPLAY_DP_AUX_BUS DRM_DISPLAY_HELPER DRM_EXEC DRM_GPUVM DRM_MSM DRM_SCHED INTERCONNECT_CLK INTERCONNECT_QCOM_BCM_VOTER INTERCONNECT_QCOM_RPMH INTERCONNECT_QCOM_RPMH_POSSIBLE INTERCONNECT_QCOM_SM8250 INTERCONNECT_QCOM_SMD_RPM PHY_QCOM_QMP_UFS PINCTRL_MSM PINCTRL_SM8250 QCOM_APCS_IPC QCOM_CLK_RPMH QCOM_COMMAND_DB QCOM_LLCC QCOM_MDT_LOADER QCOM_RPMH QCOM_RPMHPD QCOM_RPMPD QCOM_SMD_RPM QCOM_SMEM QCOM_SMP2P QCOM_SMSM QCOM_TSENS QCOM_UBWC_CONFIG REGULATOR_QCOM_RPMH REGULATOR_QCOM_SMD_RPM RPMSG_QCOM_SMD SCSI_UFS_QCOM SM_DISPCC_8250 SM_GCC_8250 SM_GPUCC_8250 SM_VIDEOCC_8250 SPMI_MSM_PMIC_ARB'
put(platform,'板级驱动','保留现版','当前为内建。改成模块须把驱动和依赖一并打入正确分区，核对首次加载、硬件绑定和恢复。')
def decide(k):
 if k in mapping:return ('设备片段','核对实装',mapping[k][1])
 if k in rules:return rules[k]
 if re.match(r'^(?:CLK_X1|IPQ|PINCTRL_|INTERCONNECT_QCOM_|MSM_GCC_|SC_|SM_|SA_|SDX_|SDM_|QCM_|QCS_|QDU_|QCOM_CLK_|QCOM_HFPLL|QCOM_A53PLL|QCOM_KRYO|SERIAL_8250|MTK_UART)', k):return ('其他平台或外设','按硬件裁剪','多平台内核常携带其他芯片或调试外设。按设备树、共用依赖和救援路径判断，不能按条目数量裁剪。')
 return ('其他配置','复核用途','结合直接依赖、最终产物和实际消费者判断。')
