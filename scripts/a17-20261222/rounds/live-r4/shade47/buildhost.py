from pathlib import Path
import hashlib,sys,os,subprocess as sp
d=Path(__file__).resolve().parent
libs=d/'lib'
g=Path(os.environ.get('KOTLIN_LIB','gradle-8.7/lib'))
java=Path(os.environ.get('TEST_JAVA','java'))
base=[g/f'kotlin-stdlib-1.9.22.jar',g/'annotations-24.0.1.jar']
compiler=base+[g/f'kotlin-{sub}-1.9.22.jar'for sub in ['compiler-embeddable','script-runtime','reflect']]+[g/'trove4j-1.0.20200330.jar']
plugin=libs/'compiler-1.5.8.1.jar'
collection=libs/'collection-jvm-1.5.0.jar'
assert hashlib.sha1(collection.read_bytes()).hexdigest()=='7ba2c69414d46ebc2dd76598bdd0a75c54281a57'
rt=base+[collection,libs/'kotlinx-coroutines-core-jvm-1.7.3.jar',libs/'runtime-desktop-1.6.0.jar',libs/'atomicfu-jvm-0.23.2.jar']
assert all(p.is_file() for p in rt+compiler+[plugin])
def cp(arr):return os.pathsep.join(str(p)for p in arr)
unit=sys.argv[1] if len(sys.argv)>1 else 'Ready'
out=d/(unit+'.jar')
sp.run([java,'-Dkotlin.environment.keepalive=false','-cp',cp(compiler),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler','-Xplugin='+str(plugin),'-no-reflect','-no-stdlib','-jvm-target','11','-classpath',cp(rt),'-d',out,d/(unit+'.kt')],check=True,cwd=d)
sp.run([java,'-cp',cp(rt+[out]),unit+'Kt'],check=True,cwd=d,timeout=45)
