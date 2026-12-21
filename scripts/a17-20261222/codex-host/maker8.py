from wifi8 import *
own()
def replace(s,a,b):
    assert s.count(a)==1,a[:32]
    return s.replace(a,b)
p=(W/'site7.py').read_text()
p=replace(p,"PROOF=ROOT/'install-01'","PROOF=E/'live-1221-01a2965a-w08'")
p=p[:p.index('ZIPHASH=')]+'''SITE=ROOT/'install-01/close-v11/site.json'
OLDIM=json.loads(SITE.read_text(encoding='utf8'))
def prior(k):
    item=OLDIM['images'][k]
    return (E/item['file'],item['size'],item['sha256'])
def cand(folder,expected):
    path=PROOF/folder
    row=json.loads((path/'manifest.json').read_text())
    check(row['sha256']==expected,'candidate pin')
    return path/row['file'],row['bytes'],expected
B={'K2':prior('k2'),'W01':cand('w01','e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db')}
V={'V11':prior('v11'),'V12':cand('v12e','aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d')}
MEDIA=prior('s03')
WIFI='/vendor/etc/wifi/wpa_supplicant_overlay.conf'
WAKE='/sys/class/net/wlan0/device/of_node/wakeup-source'
'''+p[p.index('def log('):]
p=p[:p.index('def owner():')]+'from wifi8 import own as owner\n'+p[p.index('def trusted('):]
p=p[:p.index('def verify_gates():')]+'''def verify_gates():
    note=(PROOF/'vintf-init.log').read_text()
    check(all(s in note.splitlines()for s in ['INIT_OK','COMPATIBLE','VINTF_OK']),'VINTF / init')
    b=js(PROOF/'w01/manifest.json')
    check(b['crcCount']==6904 and b['base']==B['K2'][2] and b['sha256']==B['W01'][2] and b['emptyRoundTrip']and b['repeat']and b['config']==CFG and b['kernelID']=='80a692594609c249de315b7534a968bc15a1ee26'and b['bootModules']==106 and b['vendorModules']==15,'ACK')
    check(hashfile(PROOF/'w01/modules.json')==b['modules']and hashfile(PROOF/'w01/candidate.ko')==b['ath11k']['sha256'],'module')
    v=js(PROOF/'v12e/manifest.json')
    check(v['base']==V['V11'][2]and v['sha256']==V['V12'][2] and v['entries']==700 and v['repeat'] and v['roundTrip'],'vendor')
    report=(PROOF/'v12e/build.log').read_text()
    check('PRODUCT_PATCH_DONE'in report and report.count('pinned 4 KiB exceptions 26')==2 and report.count('unlabeled 0, matching modules 15')==2 and report.count('PASS exact VINTF, init, ELF and modules')==2,'vendor checks')
    text=(E/'BASELINE.md').read_text(encoding='utf-8-sig')
    check(all(h in text for f,n,h in [B['K2'],V['V11'],MEDIA]),'baseline')
    check(B['K2'][2]=='df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594' and V['V11'][2]=='7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a' and MEDIA[2]=='289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9','base')
def archive():
    verify_gates()
    for item in [*B.values(),*V.values(),MEDIA]:local(item)
    log('baseline, candidates, controls, fallbacks, VINTF/ELF/modules verified')
'''+p[p.index('def gpt('):]
p=p[:p.index("    want='6d79")]+'''    check(kid=='80a692594609c249de315b7534a968bc15a1ee26','kernel ID')
    mods=js(PROOF/'w01/modules.json'if boot=='W01'else ROOT/'gc-pack/modules.json')
    ids=js(ROOT/'gc/live.json')['runningModules']
    for name in ('ath11k','ath11k_pci','mac80211','cfg80211','tcpm'):
        ids[name]=mods[name+'.ko']['buildId']
'''+p[p.index('    for key,value in ids.items()'):]
p=p[:p.index('    hashes={VKL')]+'''    hashes=dict(OLDIM['components'])
    hashes.update({VKL:'b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656',HWL:'35d591917c7fe70bbd51f190096d7863318a2b520d4384bcc6e27ee016f9ce85','/vendor/bin/hw/wpa_supplicant':'87e7597f62a2bbcadbf80f083458e07c37b0387aa4645d10fd8d038193b9066c','/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc':'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4','/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc':'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79'})
    if vendor=='V12':hashes[WIFI]=js(PROOF/'v12e/manifest.json')['overlay']
    else:root(t,'test ! -e '+WIFI)
    root(t,'test '+('-e 'if boot=='W01'else '! -e ')+WAKE)
'''+p[p.index("    for line in root(t,'sha256sum "):]
p=replace(p,"    verify_parts(t,boot,vendor)","    log('active ath11k',ids['ath11k'],'wakeup-source',boot=='W01','WoWLAN',root(t,'iw phy phy0 wowlan show|head -1'))\n    verify_parts(t,boot,vendor)")
p=replace(p,"if __name__=='__main__':","if __name__=='__main__':\n    owner()")
s=(W/'install7.py').read_text().replace('from site7 import *','from site8 import *').replace('TB371FC #23','TB371FC #08D')
s=replace(s,"with (PROOF/'.device.lock')","with (ROOT/'install-01/.device.lock')")
s=s[:s.index("    if kind=='vendor':")]+'''    if kind=='vendor':check((vendor,nxt)in [('V11','V12'),('V12','V11')]and boot=='W01','one vendor step')
    else:check((boot,nxt)in [('K2','W01'),('W01','K2')]and vendor=='V11','one boot step')
'''+s[s.index("    current=(E/"):]
s=replace(s,"    start=time.monotonic()\n    while time.monotonic()-start<90:", "    start=time.monotonic();hop=False\n    while time.monotonic()-start<90:")
s=replace(s,"        if mode=='bootloader' and fastboot():fbgate();log('READY FASTBOOT');return",'''        if mode=='bootloader' and fastboot():fbgate();log('READY FASTBOOT');return
        if mode=='recovery' and not hop and fastboot():
            unit=fbgate();hop=True
            code,resp=run([FB,'-s',unit,'reboot','recovery'],15)
            log('recovery hop',code,resp.replace(unit,'[unit]'))
            check(code==0,'reboot recovery')''')
s=replace(s,"    owner();archive()","    owner();archive()\n    check(not list(PROOF.glob(plan['operation']+'.*')),'retained operation exists')")
s=replace(s,"    owner();verify_gates()","    owner();verify_gates()\n    check(time.time()-plan['epoch']<240 and time.time()>=plan['epoch'],'enter stage stale')")
for fn,src in [('site8.py',p),('install8.py',s)]:
    compile(src,fn,'exec')
    (W/fn).write_bytes(src.encode())
    print(fn,hashfile(W/fn))
