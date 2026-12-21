"""Assemble audit decisions and source-faithful tables. Includes inactive/missing status in a separate full inventory."""
from boardmeta import *
from zipfile import ZipFile,ZIP_DEFLATED
import unicodedata,sys
export=q/'evidence';export.mkdir(exist_ok=True)
def save_csv(filename,heads,rows):
 with (export/(filename+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  cw=csv.writer(f);cw.writerow(heads)
  for row in rows:
   assert len(row)==len(heads),(filename,len(row))
   cw.writerow(row)
def save_tsv(filename,heads,rows):
 with (export/(filename+'.tsv')).open('w',encoding='utf-8-sig',newline='') as f:
  f.write('\t'.join(heads)+'\n')
  for row in rows:
   assert all('\r' not in str(s) and '\n' not in str(s) and '\t' not in str(s) for s in row)
   f.write('\t'.join(map(str,row))+'\n')
manifest=json.loads((q/'verified.json').read_text())
assert len(names)==3 and len(distinct)==336 and len(missing)==60
trial_order=['live','six','android','gki','live_board','live_a16','live_board_a16','six_board_a16','android_board_a16','gki_board','gki_board_a16']
cases_names={'live':'在机复算','six':'6.18','android':'Android','gki':'GKI','live_board':'在机 + 设备','live_a16':'在机 + A16','live_board_a16':'在机 + 设备 + A16','six_board_a16':'6.18 + 两片段','android_board_a16':'Android + 两片段','gki_board':'GKI + 设备','gki_board_a16':'GKI + 两片段'}
def forms(n):
 d=eff[n];numbers=stats(L,d)
 count=lambda *kk:sum(numbers.get(k,0) for k in kk)
 return [cases_names[n],len(d),count('n>y','n>m'),count('y>n','m>n'),count('y>m'),count('m>y'),count('value','value>absent','absent>value'),len(arch[n]),len(rulefail(n)),hashlib.sha256((r/(n+'.config')).read_bytes()).hexdigest()]
formsrows=[forms(n) for n in trial_order]
assert all(sum(i[2:7])==i[7] for i in formsrows)
def krow(k):
 row=K.get(k,{})
 def col(x):return row.get(x,'—')
 return [k,col('type'),col('src'),col('parent'),col('prompt'),col('dep'),col('rev'),*[km[n].get(k,{}).get('visibility','—') for n in ['live',*names]],*[km[n].get(k,{}).get('change','—') for n in ['live',*names]],*[km[n].get(k,{}).get('value','—') for n in ['live',*names]]]
def brows():
 for rule in board:
  x=board_result(rule)
  key=x[0].removeprefix('CONFIG_')
  if x[-1]=='按场景复核' and key in manual:x[-1]=manual[key]
  yield x
manual={'BT_LE':'蓝牙用户栈、控制器与外设需联测','BT_RFCOMM':'按串口协议用户和蓝牙栈确定','PM_DEBUG':'缺休眠日志时考虑诊断专版','ANON_VMA_NAME':'核对内存诊断工具','PSTORE_PMSG':'核对跨重启日志与隐私边界','SCHEDSTATS':'按性能追踪需求决定','TASK_DELAY_ACCT':'核对 I/O 延迟诊断工具','CPU_FREQ_TIMES':'核对耗电统计服务','CFS_BANDWIDTH':'核对 CPU 控制组限额使用方式','BLK_DEV_THROTTLING':'核实块设备限速需求','BLK_CGROUP_IOPRIO':'核对 I/O 服务和控制组','ZRAM_WRITEBACK':'核实后备设备、发热与写入寿命','ZRAM_MULTI_COMP':'核实内存压力和压缩器成本','THERMAL_NETLINK':'核对热服务是否依赖此接口','IPV6_OPTIMISTIC_DAD':'按 IPv6 接入时延实测','IPV6_ROUTER_PREF':'按 IPv6 路由场景实测','NETFILTER_XT_MATCH_QUOTA2':'查实际规则及 BPF 流量统计','DM_VERITY_FEC':'核对镜像的校验与纠错格式','DM_SNAPSHOT':'核对升级机制，不在现机试分区写入','DM_CRYPT':'分清文件加密和块设备加密','EROFS_FS_ZIP_ZSTD':'按实际分区压缩算法确定'}
guide=[
 ['主板供电','QCOM_GDSC','保持当前','布尔项最终均为 y。现版 clk-qcom 和 gcc-sm8250 内建，主 USB 域实测 on。'],
 ['安全与启动','默认安全模块列表','联查启动参数','编译默认列表缺 SELinux，启动参数覆盖后为 capability,selinux。当前为 Permissive。'],
 ['优先候选','用户复制与边界检查','隔离试编','HARDENED_USERCOPY、FORTIFY_SOURCE、RANDOMIZE_BASE 未开。逐项验证并评估关闭 DEVMEM。'],
 ['高速 USB','TYPEC_MUX_PS5169','保留现版','现机实际绑定。三份候选均未选，替换有回退风险。两组电脑口实测仍为 High-Speed。'],
 ['网络共享','netd、连接跟踪、流控','保留现版','三份均缺 XT_TARGET_CT、FTP/PPTP 辅助和 IPv6 rpfilter，不能以 nftables 直接替换。'],
 ['调度与内存','UCLAMP、MGLRU','已具备','实机任务与分组限幅已启用且为 20 桶，多代 LRU 运行值 0x0003。'],
 ['息屏无线','PM_USERSPACE_AUTOSLEEP','专项实测','仅随机数与 WireGuard 直接引用。短睡可保留关联，长睡仍会失去远程响应，须查实际唤醒路径。'],
 ['核数与地址','NR_CPUS、ARM64_VA_BITS','单独评估','实际 8 核，编译上限 512。39 或 48 位描述虚拟地址，三份候选与现版都用 4 KiB 页。'],
 ['存储','SCSI_UFS_CRYPTO','核对硬件','已启用文件加密，未发现 ICE 引用和块设备内联队列，不能仅凭开关认定可用。'],
 ['媒体内存','DMABUF_HEAPS_CMA','核对调用','当前 CMA 共 32 MiB，系统有两个 DMA 堆。需实证连续内存分配需求。'],
 ['模块交付','121 个实装模块','保留版本配套','15 个未随当前内核一同生成，7 个同名模块代码段不同。换核时须重核模块依赖。'],
]
def make_bundle(prefix):
 defs={}
 def add(n,header,rows):
  defs[n]={'header':header,'rows':rows}
  save_csv(n,header,rows)
 add('重点判断',['范围','字段或功能','建议','事实与判断'],guide)
 add('配置组合',['配置','输出条目','当前未开','候选关闭','内建改模块','模块改内建','参数变化','总差异','旧强约束差异','最终配置 SHA-256'],formsrows)
 add('有效差异',['符号','在机差异','领域','在机','6.18','Android','GKI','建议','判断依据','定义位置','源码 ACK GKI'],[rowk(k) for k in sorted(distinct,key=ordering)])
 add('单项实验',['符号','来源','试设','在机','单设结果','结论','联动总数','在机加两片段','源码 ACK GKI','建议','判断依据','对应实装','定义位置'],[exprow(k) for k in sorted(T,key=lambda k:(fac(k),ordering(k)))])
 add('板级规则',['名称','分组','等级','期望','在机','核验','6.18','Android','GKI','处理说明'],list(brows()))
 add('实装模块',['模块','来源','与当前源码构建比较','依赖数','导出数','实装 Build ID','源码重编 Build ID','实装 SHA-256','模块依赖'],moduledata())
 add('编译输入',['符号','状态','类型','在机','6.18 原','6.18 实','Android 原','Android 实','GKI 原','GKI 实','设备片段','A16 片段','在机加两片段','源码 ACK GKI'],[raws(k) for k in keys])
 save_tsv('Kconfig全部定义',['符号','类型','位置','所属菜单','说明','直接依赖','反向选择',*[s+'可见性' for s in ['在机','6.18','Android','GKI']],*[s+'可修改' for s in ['在机','6.18','Android','GKI']],*[s+'计算值' for s in ['在机','6.18','Android','GKI']]],(krow(k) for k in allnames))
 save_tsv('逐项精确值',['符号','在机','6.18原稿','Android原稿','GKI原稿','设备片段','Android16片段',*[cases_names[n] for n in trial_order[1:]],'ACK GKI'],([k,*[outv(raw[n],k) for n in ['live',*names,'board','a16']],*[outv(eff[n],k) for n in trial_order[1:]],outv(ref,k)] for k in allnames))
 rows=[]
 for n in names:
  for k in sorted(set(raw[n])|set(eff[n])):
   if raw[n].get(k)!=eff[n].get(k):
    rows.append([title[n],k,idx[n].get(k),outv(raw[n],k),outv(eff[n],k),difftext(n,k),K.get(k,{}).get('src','—'),km[n].get(k,{}).get('dep','—')])
 save_csv('原稿和展开差异',['配置','符号','原稿行','原值','展开值','说明','位置','依赖'],rows)
 save_csv('单设联动',['试设符号','试设值','变更符号','在机','试后'],([k,v,n,outv(L,n),outv(parse(ps/(k+'.config'))[0],n)] for k,v in T.items() for n in probe(k)[2]))
 save_csv('分组联动',['分组','符号','在机','试后'],([case.stem,k,outv(L,k),outv(d,k)] for case in sorted(ps.glob('case-*.config')) for d in [parse(case)[0]] for k in delta(d)))
 save_csv('要求未保留',['候选','规则','现机','候选结果'],([cases_names[n],k,outv(L,k),outv(eff[n],k)] for n in trial_order for k in rulefail(n)))
 save_csv('输入文件',['名称','提交','文件 Git 对象','字节','SHA-256','网址'],[[pa,manifest['commit'],obj,s,h,'https://github.com/'+manifest['repo']+'/blob/'+manifest['commit']+'/'+pa] for pa,obj,s,h in manifest['files']])
 summary()
 data=dict(tabs=defs,counts=dict(union=len(keys),declared=len(K),identifiers=len(allnames),gaps=len(missing),standalone=sum(probe(k)[0]=='单设生效' for k in missing),common=sum(val(ref,k) in ('y','m') for k in missing)),files=manifest)
 p=q/(prefix+'.json')
 p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 print(p.name,p.stat().st_size)
if __name__=='__main__':make_bundle('matrix')
