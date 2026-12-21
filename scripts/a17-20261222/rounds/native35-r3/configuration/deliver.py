"""Package public config inputs and redacted compare tables. No boot artifacts."""
from pathlib import Path
import sys,hashlib,zipfile,csv,json,io
here=Path(__file__).resolve().parent
dst=Path(sys.argv[1]);assert dst.is_dir()
sha=lambda data:hashlib.sha256(data).hexdigest()
out=dst/'TB371FC-配置全量证据.zip'
items={}
def put(n,f):
 data=(here/f).read_bytes()
 s=data.decode('utf-8-sig')
 assert not any(i in s for i in ['C:\\Users\\','/mnt/e/','E:\\TB','PRIVATE KEY-----','adb-tls-connect','192.168.','/root/ack-net.']),f
 items[n]=data
for f in sorted((here/'evidence').iterdir()):
 assert f.suffix in ('.tsv','.csv')
 put('表格/'+f.name,f)
for n,nb in [('Kconfig全部定义.tsv',18431),('逐项精确值.tsv',18431),('编译输入.csv',10077),('实装模块.csv',121),('有效差异.csv',336),('局部重编.csv',28),('板级规则.csv',291),('单项实验.csv',95)]:
 rows=list(csv.reader(io.StringIO(items['表格/'+n].decode('utf-8-sig')),delimiter='\t' if n.endswith('tsv') else ','))
 assert len(rows)==nb+1 and all(len(r)==len(rows[0]) for r in rows),(n,len(rows))
v=json.loads((here/'verified.json').read_text())
put('原始输入/verified.json','verified.json')
for name,_,sz,digest in v['files']:
 n=Path(name).name
 put('原始输入/'+n,n)
 assert len(items['原始输入/'+n])==sz and sha(items['原始输入/'+n])==digest
for f in sorted((here/'audit.PncZov').glob('*.config')):put('展开配置/'+f.name,f)
for f in ['installed.config','ack-gki.request','rules.r2s37K/ack-gki.config']:
 put('参考/'+Path(f).name,f)
for p in ('live','six','android','gki'):
 for ext in ['csv','json']:
  f=p+'-kmi.'+ext;put('模块/'+f,f)
 b=json.loads(items['模块/'+p+'-kmi.json'])
 assert b['affected']==(0 if p=='live' else 121)
 assert sha(items['展开配置/'+p+'.config'])==b['config']
for n in ('compare-build.log','gdsc-check.log','layout-results.json','function-delta.csv','board-current.tsv'):put('核验/'+n,n)
items['说明.md']=('''# TB371FC 原生内核配置核对

核对的分支为 [config-test](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/409241f12bcadf0325ab547db7d0eae5c4808567)。使用 ACK 6.18.65 的同一套 Kconfig 与 Android Clang r596125。压缩包仅含对照证据。

1. 原始输入保留分支中 5 个配置文件、对应的 Git 对象和 SHA-256。参考目录包含实装与 ACK GKI。展开配置为相同构建环境中求解依赖后的 11 份结果。
2. 表格目录的“逐项精确值”和“Kconfig全部定义”覆盖 18,431 项。包括源码中的 18,421 项与额外 10 个名称。编译输入的并集为 10,077 项。各种组合中有效差异合计 336 项。单项实验按 95 个独立输入复算，局部重编覆盖 28 种场景。
3. 模块目录的 live 对应当前，six、android、gki 对应三份独立构建。实装 121 个模块在各候选均需重新配套。逐符号校验、模块布局与全量构建是不同口径，不能用编译成功代替装机回归。12 组 GDSC 对照的写法虽有警告，等效配置均为 y。
4. 建议按文本导入 CSV 和 TSV，避免自动把配置值转成数字或公式。SHA256SUMS 按压缩包内路径列出其余每个文件。包中没有镜像、密钥、设备身份或自动安装程序。
''').encode()
items['SHA256SUMS']=''.join(sha(v)+'  '+n+'\n' for n,v in sorted(items.items())).encode()
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for n,v in sorted(items.items()):
  info=zipfile.ZipInfo(n,(2026,12,20,12,40,0));info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,v)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None and set(z.namelist())==set(items)
 for line in z.read('SHA256SUMS').decode().splitlines():
  h,n=line.split('  ',1);assert sha(z.read(n))==h
print('PASS',len(items),'entries',out.stat().st_size,sha(out.read_bytes()))
